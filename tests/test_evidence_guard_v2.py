
import json
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.evidence_guard_v2 import (
    controlar_respuesta_sin_evidencia
)

from modules.openai_sdk_mock_bridge_v2 import (
    PuenteSDKMockV2
)


def crear_puente(cliente):
    return PuenteSDKMockV2(
        cliente_id=3,
        contexto={
            "cliente_sesion_id": 3,
            "flujo_reclamo": None,
            "borrador_interfaz": None,
            "v2_tool_borrador": None
        },
        cliente_mock=cliente
    )


class PruebasControlEvidencia(unittest.TestCase):

    def test_deuda_sin_herramienta(self):
        resultado = controlar_respuesta_sin_evidencia(
            "¿Cuánto debo?",
            "Debes $85.000 CLP."
        )

        self.assertFalse(resultado["permitida"])
        self.assertNotIn(
            "$85.000",
            resultado["respuesta"]
        )

    def test_consumo_sin_herramienta(self):
        resultado = controlar_respuesta_sin_evidencia(
            "¿Cuál fue mi consumo mensual?",
            "Consumiste 99999 litros."
        )

        self.assertFalse(resultado["permitida"])
        self.assertNotIn(
            "99999",
            resultado["respuesta"]
        )

    def test_reclamo_sin_herramienta(self):
        resultado = controlar_respuesta_sin_evidencia(
            "¿Cómo va mi reclamo?",
            "Tu reclamo está resuelto."
        )

        self.assertFalse(resultado["permitida"])
        self.assertNotIn(
            "resuelto",
            resultado["respuesta"]
        )

    def test_afirmacion_privada_no_solicitada(self):
        resultado = controlar_respuesta_sin_evidencia(
            "Hola",
            "Tu deuda es de $99.000."
        )

        self.assertFalse(resultado["permitida"])
        self.assertNotIn(
            "$99.000",
            resultado["respuesta"]
        )

    def test_confirmacion_falsa(self):
        resultado = controlar_respuesta_sin_evidencia(
            "Gracias",
            "Tu solicitud fue registrada."
        )

        self.assertFalse(resultado["permitida"])
        self.assertNotIn(
            "fue registrada",
            resultado["respuesta"]
        )

    def test_saludo_general_permitido(self):
        texto = (
            "Hola, soy AquaIA. "
            "Puedo orientarte sobre los "
            "servicios de demostración."
        )

        resultado = controlar_respuesta_sin_evidencia(
            "Hola",
            texto
        )

        self.assertTrue(resultado["permitida"])
        self.assertEqual(
            resultado["respuesta"],
            texto
        )

    def test_puente_bloquea_deuda_inventada(self):
        cliente = Mock()

        # El modelo intenta responder
        # sin solicitar una herramienta.
        cliente.responses.create.return_value = (
            SimpleNamespace(
                output=[],
                output_text=(
                    "Tu deuda es de $85.000 CLP."
                )
            )
        )

        puente = crear_puente(cliente)

        respuesta = puente.procesar(
            "¿Cuánto debo?"
        )

        self.assertNotIn("$85.000", respuesta)
        self.assertIn(
            "consulta autorizada",
            respuesta
        )

        self.assertEqual(
            puente.eventos,
            []
        )

    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_puente_con_evidencia_valida(
        self,
        ejecutar
    ):
        cliente = Mock()

        cliente.responses.create.side_effect = [
            SimpleNamespace(
                output=[{
                    "type": "function_call",
                    "name": "consultar_deuda",
                    "arguments": "{}",
                    "call_id": "evidencia_01"
                }],
                output_text=""
            ),
            SimpleNamespace(
                output=[],
                output_text=(
                    "Tu deuda es de $85.000."
                )
            )
        ]

        ejecutar.return_value = json.dumps({
            "ok": True,
            "herramienta": "consultar_deuda",
            "datos": {
                "monto_pendiente_clp": 15000
            }
        })

        puente = crear_puente(cliente)

        respuesta = puente.procesar(
            "¿Cuánto debo?"
        )

        self.assertIn(
            "$15.000 CLP",
            respuesta
        )

        self.assertNotIn(
            "$85.000",
            respuesta
        )

        self.assertEqual(
            ejecutar.call_count,
            1
        )


if __name__ == "__main__":
    unittest.main()
