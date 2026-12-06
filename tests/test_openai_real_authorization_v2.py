
import os
import subprocess
import sys
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.openai_real_once_v2 import (
    EjecutorUnaLlamada,
    PruebaRealNoAutorizada,
    FRASE_AUTORIZACION,
    construir_solicitud
)


RAIZ = Path(__file__).resolve().parents[1]


def entorno_ficticio():
    return {
        "AQUAIA_ENABLE_REAL_TEST": "YES",
        "OPENAI_API_KEY": "CLAVE_SOLO_DE_PRUEBA"
    }


class PruebasAutorizacionFinal(unittest.TestCase):

    def test_revision_no_necesita_clave(self):
        """
        Preparar no importa OpenAI
        ni realiza conexiones.
        """
        with patch.dict(
            os.environ, {}, clear=True
        ):
            with patch(
                "socket.socket.connect",
                side_effect=AssertionError(
                    "No se permite Internet"
                )
            ):
                estado = EjecutorUnaLlamada().preparar()

        self.assertFalse(
            estado["ejecucion_real_habilitada"]
        )

        self.assertEqual(
            estado["herramientas"], 0
        )

    def test_live_bloqueado_aunque_confirmen(self):
        """
        Una frase correcta no basta:
        debe existir habilitacion explicita.
        """
        with patch.dict(
            os.environ,
            {
                "AQUAIA_ENABLE_REAL_TEST": "NO",
                "OPENAI_API_KEY": (
                    "CLAVE_SOLO_DE_PRUEBA"
                )
            },
            clear=True
        ):
            fabrica = Mock()

            with self.assertRaises(
                PruebaRealNoAutorizada
            ):
                EjecutorUnaLlamada().ejecutar(
                    FRASE_AUTORIZACION,
                    client_factory=fabrica
                )

            fabrica.assert_not_called()

    def test_solicitud_exacta_sintetica(self):
        solicitud = construir_solicitud()

        self.assertEqual(
            set(solicitud),
            {
                "model",
                "instructions",
                "input",
                "tools",
                "store",
                "max_output_tokens"
            }
        )

        self.assertEqual(
            solicitud["model"],
            "gpt-5.4-mini"
        )

        self.assertEqual(
            solicitud["tools"], []
        )

        self.assertIs(
            solicitud["store"], False
        )

        self.assertEqual(
            solicitud["max_output_tokens"],
            200
        )

        self.assertNotIn(
            "cliente_id",
            str(solicitud)
        )

        self.assertNotIn(
            "CLAVE_SOLO_DE_PRUEBA",
            str(solicitud)
        )

    @patch.dict(
        os.environ,
        entorno_ficticio(),
        clear=True
    )
    def test_una_llamada_con_sdk_simulado(self):
        cliente = Mock()

        cliente.responses.create.return_value = (
            SimpleNamespace(
                status="completed",
                output_text=(
                    "Hola, soy AquaIA."
                )
            )
        )

        fabrica = Mock(return_value=cliente)

        resultado = EjecutorUnaLlamada().ejecutar(
            FRASE_AUTORIZACION,
            client_factory=fabrica
        )

        self.assertTrue(resultado["correcto"])

        self.assertEqual(
            cliente.responses.create.call_count,
            1
        )

        self.assertEqual(
            cliente.responses.create.call_args.kwargs,
            construir_solicitud()
        )

        opciones = fabrica.call_args.kwargs

        self.assertEqual(
            opciones["max_retries"], 0
        )

        self.assertEqual(
            opciones["timeout"], 10.0
        )

    @patch.dict(
        os.environ,
        entorno_ficticio(),
        clear=True
    )
    def test_error_no_repite_solicitud(self):
        cliente = Mock()

        error = RuntimeError(
            "Error HTTP simulado"
        )
        error.status_code = 429

        cliente.responses.create.side_effect = error

        fabrica = Mock(return_value=cliente)
        ejecutor = EjecutorUnaLlamada()

        resultado = ejecutor.ejecutar(
            FRASE_AUTORIZACION,
            client_factory=fabrica
        )

        self.assertFalse(resultado["correcto"])

        self.assertEqual(
            resultado["motivo"],
            "limite_o_cuota"
        )

        with self.assertRaises(
            PruebaRealNoAutorizada
        ):
            ejecutor.ejecutar(
                FRASE_AUTORIZACION,
                client_factory=fabrica
            )

        self.assertEqual(
            cliente.responses.create.call_count,
            1
        )

    def test_programa_live_sin_habilitacion(self):
        """
        Ejecuta el programa --live
        con una clave FICTICIA y con
        la habilitacion desactivada.

        No se permite crear el cliente real.
        """
        entorno = os.environ.copy()

        entorno["AQUAIA_ENABLE_REAL_TEST"] = "NO"
        entorno["OPENAI_API_KEY"] = (
            "CLAVE_SOLO_DE_PRUEBA"
        )

        proceso = subprocess.run(
            [
                sys.executable,
                "primera_llamada_real_aquaia_v2.py",
                "--live"
            ],
            input=FRASE_AUTORIZACION + "\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=RAIZ,
            env=entorno,
            timeout=10
        )

        self.assertNotEqual(
            proceso.returncode, 0
        )

        self.assertIn(
            "Prueba bloqueada",
            proceso.stdout
        )

        self.assertNotIn(
            "CLAVE_SOLO_DE_PRUEBA",
            proceso.stdout + proceso.stderr
        )


if __name__ == "__main__":
    unittest.main()
