
import unittest
from unittest.mock import Mock

from modules.openai_gateway_v2 import (
    OpenAIGatewayV2,
    ConexionOpenAIDesactivada
)


class PruebasGatewayOpenAI(unittest.TestCase):

    def setUp(self):
        self.solicitud = {
            "model": "gpt-4.1-mini",
            "instructions": "Asistente ficticio.",
            "input": [
                {
                    "role": "user",
                    "content": "Hola"
                }
            ],
            "tools": [],
            "store": False
        }

    def test_bloqueado_por_defecto(self):
        gateway = OpenAIGatewayV2()

        with self.assertRaises(
            ConexionOpenAIDesactivada
        ):
            gateway.crear_respuesta(
                self.solicitud
            )

    def test_no_llama_cliente_en_modo_disabled(self):
        cliente = Mock()

        gateway = OpenAIGatewayV2(
            modo="disabled",
            cliente_mock=cliente
        )

        with self.assertRaises(
            ConexionOpenAIDesactivada
        ):
            gateway.crear_respuesta(
                self.solicitud
            )

        cliente.responses.create.assert_not_called()

    def test_rechaza_modo_live(self):
        with self.assertRaises(ValueError):
            OpenAIGatewayV2(modo="live")

    def test_mock_sin_red(self):
        cliente = Mock()
        cliente.responses.create.return_value = {
            "output": [],
            "output_text": "Respuesta simulada"
        }

        gateway = OpenAIGatewayV2(
            modo="mock",
            cliente_mock=cliente
        )

        respuesta = gateway.crear_respuesta(
            self.solicitud
        )

        self.assertEqual(
            respuesta["output_text"],
            "Respuesta simulada"
        )

        cliente.responses.create.assert_called_once()

    def test_rechaza_almacenamiento_activado(self):
        cliente = Mock()
        solicitud = dict(self.solicitud)
        solicitud["store"] = True

        gateway = OpenAIGatewayV2(
            modo="mock",
            cliente_mock=cliente
        )

        with self.assertRaises(ValueError):
            gateway.crear_respuesta(solicitud)

        cliente.responses.create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
