
import os
import socket
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.controlled_openai_client_v2 import (
    ConexionRealBloqueada,
    MAX_OUTPUT_TOKENS,
    TIMEOUT_SEGUNDOS,
    MAX_REINTENTOS,
    crear_cliente_openai_real,
    preparar_solicitud_controlada,
    configuracion_controlada,
    ejecutar_cliente_controlado
)

from modules.openai_live_preflight_v2 import (
    SimuladorPreflight
)


class PruebasClienteOpenAIControlado(
    unittest.TestCase
):

    def test_creacion_real_bloqueada(self):
        with self.assertRaises(
            ConexionRealBloqueada
        ):
            crear_cliente_openai_real()

    def test_solicitud_sin_herramientas(self):
        solicitud = preparar_solicitud_controlada()

        self.assertEqual(
            solicitud["tools"], []
        )

        self.assertIs(
            solicitud["store"], False
        )

        self.assertEqual(
            solicitud["max_output_tokens"],
            MAX_OUTPUT_TOKENS
        )

    def test_configuracion_con_limites(self):
        datos = configuracion_controlada()

        self.assertEqual(
            datos["timeout_segundos"],
            TIMEOUT_SEGUNDOS
        )

        self.assertEqual(
            datos["max_reintentos"],
            MAX_REINTENTOS
        )

        self.assertEqual(
            datos["solicitudes_reales_permitidas"],
            0
        )

        self.assertFalse(
            datos["conexion_real_habilitada"]
        )

    @patch.dict(os.environ, {
        "OPENAI_API_KEY": "CLAVE_TEMPORAL_FICTICIA"
    })
    def test_clave_no_activa_cliente(self):

        solicitud = preparar_solicitud_controlada()

        self.assertNotIn(
            "CLAVE_TEMPORAL_FICTICIA",
            str(solicitud)
        )

        with self.assertRaises(
            ConexionRealBloqueada
        ):
            crear_cliente_openai_real()

    def test_simulacion_funciona(self):
        simulador = SimuladorPreflight()

        resultado = ejecutar_cliente_controlado(
            simulador
        )

        self.assertEqual(
            resultado["llamadas_reales"],
            0
        )

        self.assertEqual(
            resultado["llamadas_simuladas"],
            1
        )

        self.assertIn(
            "AquaIA",
            resultado["respuesta"]
        )

    def test_rechaza_respuesta_incompleta(self):
        simulador = SimuladorPreflight()

        simulador.create = Mock(
            return_value=SimpleNamespace(
                status="incomplete",
                output_text=""
            )
        )

        with self.assertRaises(
            ConexionRealBloqueada
        ):
            ejecutar_cliente_controlado(
                simulador
            )

    def test_rechaza_respuesta_vacia(self):
        simulador = SimuladorPreflight()

        simulador.create = Mock(
            return_value=SimpleNamespace(
                status="completed",
                output_text=""
            )
        )

        with self.assertRaises(
            ConexionRealBloqueada
        ):
            ejecutar_cliente_controlado(
                simulador
            )

    def test_rechaza_cliente_externo(self):
        cliente = Mock()

        with self.assertRaises(
            ConexionRealBloqueada
        ):
            ejecutar_cliente_controlado(
                simulador=cliente
            )

        cliente.responses.create.assert_not_called()

    def test_simulacion_sin_conexion_red(self):
        simulador = SimuladorPreflight()

        with patch.object(
            socket.socket,
            "connect",
            side_effect=AssertionError(
                "Conexion de red prohibida"
            )
        ):
            resultado = ejecutar_cliente_controlado(
                simulador
            )

        self.assertEqual(
            resultado["llamadas_reales"],
            0
        )


if __name__ == "__main__":
    unittest.main()
