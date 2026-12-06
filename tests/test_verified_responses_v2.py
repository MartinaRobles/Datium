
import json
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.verified_responses_v2 import (
    ResultadoNoVerificable,
    redactar_resultado_verificado,
    verificar_texto_sin_herramientas
)

from modules.openai_sdk_mock_bridge_v2 import (
    PuenteSDKMockV2
)


def resultado_deuda(monto):
    return {
        "nombre": "consultar_deuda",
        "datos": {
            "ok": True,
            "herramienta": "consultar_deuda",
            "datos": {
                "monto_pendiente_clp": monto
            }
        }
    }


def llamada_mock(nombre, call_id="llamada_1"):
    return SimpleNamespace(
        output=[{
            "type": "function_call",
            "name": nombre,
            "arguments": "{}",
            "call_id": call_id
        }],
        output_text=""
    )


def mensaje_mock(texto):
    return SimpleNamespace(
        output=[],
        output_text=texto
    )


class PruebasRespuestasVerificadas(unittest.TestCase):

    def test_monto_correcto_desde_backend(self):
        respuesta = redactar_resultado_verificado([
            resultado_deuda(15000)
        ])

        self.assertIn("$15.000 CLP", respuesta)
        self.assertNotIn("$150.000", respuesta)

    def test_rechaza_monto_invalido(self):

        for monto in (
            -1,
            float("nan"),
            float("inf"),
            "15000",
            True
        ):
            with self.subTest(monto=str(monto)):
                with self.assertRaises(
                    ResultadoNoVerificable
                ):
                    redactar_resultado_verificado([
                        resultado_deuda(monto)
                    ])

    def test_rechaza_herramienta_inconsistente(self):
        item = resultado_deuda(15000)

        item["datos"]["herramienta"] = (
            "consultar_ultimo_reclamo"
        )

        with self.assertRaises(
            ResultadoNoVerificable
        ):
            redactar_resultado_verificado([
                item
            ])

    def test_bloquea_registro_sin_herramienta(self):
        respuesta = verificar_texto_sin_herramientas(
            "Tu reclamo fue registrado correctamente."
        )

        self.assertIn(
            "No tengo una confirmación",
            respuesta
        )

        self.assertNotIn(
            "registrado correctamente",
            respuesta
        )

    def test_borrador_no_equivale_a_registro(self):
        respuesta = redactar_resultado_verificado([{
            "nombre": "preparar_borrador_reclamo",
            "datos": {
                "ok": True,
                "herramienta": (
                    "preparar_borrador_reclamo"
                ),
                "datos": {
                    "estado": "pendiente_confirmacion",
                    "token": "TOKEN_PRIVADO_FICTICIO"
                }
            }
        }])

        self.assertIn(
            "No se ha registrado",
            respuesta
        )

        self.assertNotIn(
            "TOKEN_PRIVADO_FICTICIO",
            respuesta
        )

    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_puente_corrige_cifra_inventada(
        self,
        ejecutar
    ):
        cliente = Mock()

        cliente.responses.create.side_effect = [
            llamada_mock("consultar_deuda"),
            mensaje_mock(
                "Tu deuda es de $150.000 CLP."
            )
        ]

        ejecutar.return_value = json.dumps({
            "ok": True,
            "herramienta": "consultar_deuda",
            "datos": {
                "monto_pendiente_clp": 15000
            }
        })

        puente = PuenteSDKMockV2(
            cliente_id=3,
            contexto={
                "cliente_sesion_id": 3,
                "flujo_reclamo": None,
                "borrador_interfaz": None,
                "v2_tool_borrador": None
            },
            cliente_mock=cliente
        )

        respuesta = puente.procesar(
            "¿Cuánto debo?"
        )

        self.assertIn("$15.000", respuesta)
        self.assertNotIn("$150.000", respuesta)

        # Solo una herramienta fue ejecutada.
        self.assertEqual(
            ejecutar.call_count,
            1
        )

    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_puente_combina_dos_resultados(
        self,
        ejecutar
    ):
        cliente = Mock()

        cliente.responses.create.side_effect = [
            SimpleNamespace(
                output=[
                    {
                        "type": "function_call",
                        "name": "consultar_deuda",
                        "arguments": "{}",
                        "call_id": "deuda_1"
                    },
                    {
                        "type": "function_call",
                        "name": (
                            "consultar_comparacion_consumo"
                        ),
                        "arguments": "{}",
                        "call_id": "consumo_1"
                    }
                ],
                output_text=""
            ),
            mensaje_mock(
                "Tu deuda es de $900.000 y "
                "tu consumo fue de 99999 litros."
            )
        ]

        ejecutar.side_effect = [
            json.dumps({
                "ok": True,
                "herramienta": "consultar_deuda",
                "datos": {
                    "monto_pendiente_clp": 15000
                }
            }),
            json.dumps({
                "ok": True,
                "herramienta": (
                    "consultar_comparacion_consumo"
                ),
                "datos": {
                    "metricas": {}
                }
            })
        ]

        puente = PuenteSDKMockV2(
            cliente_id=3,
            contexto={
                "cliente_sesion_id": 3,
                "flujo_reclamo": None,
                "borrador_interfaz": None,
                "v2_tool_borrador": None
            },
            cliente_mock=cliente
        )

        respuesta = puente.procesar(
            "¿Cuánto debo y cómo cambió mi consumo?"
        )

        self.assertEqual(ejecutar.call_count, 2)

        self.assertIn("$15.000", respuesta)

        self.assertIn(
            "comparación de consumo sintético",
            respuesta
        )

        self.assertNotIn("$900.000", respuesta)
        self.assertNotIn("99999", respuesta)


if __name__ == "__main__":
    unittest.main()
