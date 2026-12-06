
import os
import socket
import unittest

from unittest.mock import patch

from modules.openai_http_transport_v2 import (
    TransporteAquaIABloqueado,
    RESPUESTA_FICTICIA,
    ejecutar_transporte_simulado
)


class PruebasTransporteOpenAI(unittest.TestCase):

    def test_respuesta_sdk_simulada(self):
        resultado = ejecutar_transporte_simulado()

        self.assertTrue(resultado["correcto"])
        self.assertEqual(
            resultado["respuesta"],
            RESPUESTA_FICTICIA
        )
        self.assertEqual(
            resultado["llamadas_reales"],
            0
        )

    def test_una_sola_solicitud(self):
        resultado = ejecutar_transporte_simulado()

        self.assertEqual(
            resultado["llamadas_interceptadas"],
            1
        )

    def test_parametros_seguros(self):
        resultado = ejecutar_transporte_simulado()

        registro = resultado["metadatos"][0]

        self.assertEqual(
            registro["ruta"],
            "/v1/responses"
        )
        self.assertIs(
            registro["store"], False
        )
        self.assertEqual(
            registro["herramientas"], 0
        )
        self.assertEqual(
            registro["max_output_tokens"],
            120
        )

    def test_error_401_simulado(self):
        resultado = ejecutar_transporte_simulado(
            estado_http=401
        )

        self.assertFalse(resultado["correcto"])
        self.assertEqual(
            resultado["estado_http"], 401
        )
        self.assertEqual(
            resultado["llamadas_interceptadas"],
            1
        )

    def test_error_429_sin_reintentos(self):
        resultado = ejecutar_transporte_simulado(
            estado_http=429
        )

        self.assertFalse(resultado["correcto"])
        self.assertEqual(
            resultado["estado_http"], 429
        )
        self.assertEqual(
            resultado["llamadas_interceptadas"],
            1
        )

    def test_error_500_sin_reintentos(self):
        resultado = ejecutar_transporte_simulado(
            estado_http=500
        )

        self.assertFalse(resultado["correcto"])
        self.assertEqual(
            resultado["estado_http"], 500
        )
        self.assertEqual(
            resultado["llamadas_interceptadas"],
            1
        )

    def test_modo_real_bloqueado(self):
        with self.assertRaises(
            TransporteAquaIABloqueado
        ):
            ejecutar_transporte_simulado(
                modo="live"
            )

    @patch.dict(os.environ, {
        "OPENAI_API_KEY": (
            "CLAVE_TEMPORAL_DE_PRUEBA"
        )
    })
    def test_no_utiliza_clave_ni_red(self):

        # Protección adicional:
        # cualquier intento de abrir una
        # conexion TCP debe fallar.
        with patch.object(
            socket.socket,
            "connect",
            side_effect=AssertionError(
                "Conexion real prohibida"
            )
        ):
            resultado = (
                ejecutar_transporte_simulado()
            )

        self.assertEqual(
            resultado["llamadas_reales"],
            0
        )

        self.assertNotIn(
            "CLAVE_TEMPORAL_DE_PRUEBA",
            str(resultado)
        )


if __name__ == "__main__":
    unittest.main()
