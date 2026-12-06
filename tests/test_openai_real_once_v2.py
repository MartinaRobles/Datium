
import os
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.openai_real_once_v2 import (
    EjecutorUnaLlamada,
    PruebaRealNoAutorizada,
    FRASE_AUTORIZACION,
    construir_solicitud
)


def entorno_autorizado():
    return {
        "AQUAIA_ENABLE_REAL_TEST": "YES",
        "OPENAI_API_KEY": "CLAVE_FICTICIA"
    }


class PruebasPrimeraConexion(unittest.TestCase):

    def test_bloqueado_por_defecto(self):
        with patch.dict(
            os.environ, {}, clear=True
        ):
            ejecutor = EjecutorUnaLlamada()

            with self.assertRaises(
                PruebaRealNoAutorizada
            ):
                ejecutor.ejecutar(
                    FRASE_AUTORIZACION
                )

    @patch.dict(
        os.environ,
        entorno_autorizado()
    )
    def test_rechaza_frase_incorrecta(self):
        ejecutor = EjecutorUnaLlamada()

        with self.assertRaises(
            PruebaRealNoAutorizada
        ):
            ejecutor.ejecutar(
                "si"
            )

    def test_solicitud_sintetica(self):
        solicitud = construir_solicitud()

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

    @patch.dict(
        os.environ,
        entorno_autorizado()
    )
    def test_una_llamada_con_cliente_mock(self):
        cliente = Mock()

        cliente.responses.create.return_value = (
            SimpleNamespace(
                status="completed",
                output_text=(
                    "Hola, soy AquaIA."
                )
            )
        )

        fabrica = Mock(
            return_value=cliente
        )

        ejecutor = EjecutorUnaLlamada()

        resultado = ejecutor.ejecutar(
            FRASE_AUTORIZACION,
            client_factory=fabrica
        )

        self.assertTrue(resultado["correcto"])

        self.assertEqual(
            cliente.responses.create.call_count,
            1
        )

        argumentos_cliente = (
            fabrica.call_args.kwargs
        )

        self.assertEqual(
            argumentos_cliente["max_retries"],
            0
        )

        self.assertEqual(
            argumentos_cliente["timeout"],
            10.0
        )

    @patch.dict(
        os.environ,
        entorno_autorizado()
    )
    def test_no_repite_llamada(self):
        cliente = Mock()

        cliente.responses.create.return_value = (
            SimpleNamespace(
                status="completed",
                output_text="Respuesta."
            )
        )

        ejecutor = EjecutorUnaLlamada()

        ejecutor.ejecutar(
            FRASE_AUTORIZACION,
            client_factory=lambda **kw: cliente
        )

        with self.assertRaises(
            PruebaRealNoAutorizada
        ):
            ejecutor.ejecutar(
                FRASE_AUTORIZACION,
                client_factory=lambda **kw: cliente
            )

        self.assertEqual(
            cliente.responses.create.call_count,
            1
        )

    @patch.dict(
        os.environ,
        entorno_autorizado()
    )
    def test_error_429_no_reintenta(self):
        cliente = Mock()

        error = RuntimeError(
            "Limite simulado"
        )
        error.status_code = 429

        cliente.responses.create.side_effect = (
            error
        )

        ejecutor = EjecutorUnaLlamada()

        resultado = ejecutor.ejecutar(
            FRASE_AUTORIZACION,
            client_factory=lambda **kw: cliente
        )

        self.assertFalse(
            resultado["correcto"]
        )

        self.assertEqual(
            resultado["motivo"],
            "limite_o_cuota"
        )

        self.assertEqual(
            cliente.responses.create.call_count,
            1
        )

    def test_preparar_no_crea_cliente(self):
        ejecutor = EjecutorUnaLlamada()

        with patch(
            "socket.socket.connect",
            side_effect=AssertionError(
                "Conexion prohibida"
            )
        ):
            resultado = ejecutor.preparar()

        self.assertFalse(
            resultado[
                "ejecucion_real_habilitada"
            ]
        )

    @patch.dict(
        os.environ,
        entorno_autorizado()
    )
    def test_no_muestra_clave(self):
        cliente = Mock()

        cliente.responses.create.return_value = (
            SimpleNamespace(
                status="completed",
                output_text="Hola."
            )
        )

        ejecutor = EjecutorUnaLlamada()

        resultado = ejecutor.ejecutar(
            FRASE_AUTORIZACION,
            client_factory=lambda **kw: cliente
        )

        self.assertNotIn(
            "CLAVE_FICTICIA",
            str(resultado)
        )


if __name__ == "__main__":
    unittest.main()
