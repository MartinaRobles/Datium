
import os
import unittest

from unittest.mock import patch

from modules.openai_live_preflight_v2 import (
    PruebaRealDesactivada,
    SimuladorPreflight,
    crear_solicitud_ficticia,
    ejecutar_preflight,
    estado_preparacion
)


class PruebasPreflightOpenAI(unittest.TestCase):

    def test_live_esta_bloqueado(self):
        with self.assertRaises(
            PruebaRealDesactivada
        ):
            ejecutar_preflight(
                modo="live"
            )

    @patch.dict(os.environ, {
        "OPENAI_API_KEY": "CLAVE_FICTICIA"
    })
    def test_clave_no_activa_live(self):
        estado = estado_preparacion()

        self.assertTrue(
            estado["clave_configurada"]
        )

        self.assertFalse(
            estado["conexion_real_habilitada"]
        )

        with self.assertRaises(
            PruebaRealDesactivada
        ):
            ejecutar_preflight("live")

    def test_solicitud_no_guarda_respuesta(self):
        solicitud = crear_solicitud_ficticia()

        self.assertIs(
            solicitud["store"],
            False
        )

    def test_sin_herramientas_operacionales(self):
        solicitud = crear_solicitud_ficticia()

        self.assertEqual(
            solicitud["tools"],
            []
        )

    def test_no_incluye_datos_privados(self):
        solicitud = crear_solicitud_ficticia()

        self.assertEqual(
            len(solicitud["input"]),
            1
        )

        mensaje = (
            solicitud["input"][0]["content"]
        )

        self.assertIn(
            "cliente ficticio",
            mensaje
        )

        self.assertNotIn(
            "cliente_id",
            str(solicitud)
        )

        self.assertNotIn(
            "OPENAI_API_KEY",
            str(solicitud)
        )

    def test_mock_responde_sin_api(self):
        resultado = ejecutar_preflight()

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

    def test_rechaza_cliente_externo(self):
        class ClienteExterno:
            pass

        with self.assertRaises(
            PruebaRealDesactivada
        ):
            ejecutar_preflight(
                modo="mock",
                cliente=ClienteExterno()
            )

    def test_no_hace_conexiones_de_red(self):
        with patch(
            "socket.socket.connect",
            side_effect=AssertionError(
                "Conexion externa prohibida"
            )
        ):
            cliente = SimuladorPreflight()

            resultado = ejecutar_preflight(
                cliente=cliente
            )

        self.assertEqual(
            resultado["llamadas_reales"],
            0
        )

        self.assertEqual(
            len(cliente.llamadas),
            1
        )


if __name__ == "__main__":
    unittest.main()
