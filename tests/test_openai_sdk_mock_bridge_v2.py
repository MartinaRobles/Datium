
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.openai_sdk_mock_bridge_v2 import (
    PuenteSDKMockV2,
    ErrorPuenteSDK
)



def respuesta_llamadas(llamadas):
    return SimpleNamespace(
        output=[
            {
                "type": "function_call",
                "name": nombre,
                "arguments": "{}",
                "call_id": identificador
            }
            for nombre, identificador in llamadas
        ],
        output_text=""
    )


def respuesta_final(texto):
    return SimpleNamespace(
        output=[{
            "type": "message",
            "role": "assistant",
            "content": [{
                "type": "output_text",
                "text": texto
            }]
        }],
        output_text=texto
    )


class PruebasPuenteSDKMock(unittest.TestCase):

    def setUp(self):

        self.cliente = Mock()

        self.contexto = {
            "cliente_sesion_id": 3,
            "flujo_reclamo": None,
            "borrador_interfaz": None,
            "v2_tool_borrador": None
        }

        self.puente = PuenteSDKMockV2(
            cliente_id=3,
            contexto=self.contexto,
            cliente_mock=self.cliente
        )

    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_dos_herramientas_en_un_turno(
        self, ejecutar
    ):

        self.cliente.responses.create.side_effect = [
            respuesta_llamadas([
                ("consultar_deuda", "call_deuda"),
                (
                    "consultar_comparacion_consumo",
                    "call_consumo"
                )
            ]),
            respuesta_final(
                "La deuda ficticia es $15.000 "
                "y el consumo aumentó."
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
                    "periodo": "mes",
                    "metricas": {}
                }
            })
        ]

        texto = self.puente.procesar(
            "¿Cuánto debo y cómo cambió mi consumo?"
        )

        self.assertIn("$15.000", texto)

        self.assertEqual(
            ejecutar.call_count,
            2
        )

        self.assertEqual(
            self.cliente.responses.create.call_count,
            2
        )

        segunda_solicitud = (
            self.cliente.responses.create
            .call_args_list[1].kwargs
        )

        resultados = [
            item
            for item in segunda_solicitud["input"]
            if item.get("type")
            == "function_call_output"
        ]

        self.assertEqual(
            {
                item["call_id"]
                for item in resultados
            },
            {"call_deuda", "call_consumo"}
        )

        self.assertFalse(
            segunda_solicitud["store"]
        )

    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_memoria_entre_turnos(
        self, ejecutar
    ):

        self.cliente.responses.create.side_effect = [
            respuesta_final("Primera respuesta."),
            respuesta_final("Segunda respuesta.")
        ]

        self.puente.procesar("Hola")
        self.puente.procesar("¿Puedes continuar?")

        segunda = (
            self.cliente.responses.create
            .call_args_list[1].kwargs
        )

        self.assertEqual(
            segunda["input"][0]["content"],
            "Hola"
        )

        self.assertEqual(
            segunda["input"][1]["content"],
            "Primera respuesta."
        )

        ejecutar.assert_not_called()

    def test_guardado_prohibido(self):

        self.cliente.responses.create.return_value = (
            respuesta_llamadas([
                (
                    "guardar_solicitud",
                    "call_prohibida"
                )
            ])
        )

        texto = self.puente.procesar(
            "Registra mi reclamo sin confirmar"
        )

        self.assertIn(
            "No pude completar",
            texto
        )

        self.assertIsNone(
            self.contexto["v2_tool_borrador"]
        )

        self.assertEqual(
            self.cliente.responses.create.call_count,
            1
        )

    def test_cliente_real_rechazado(self):

        class ClienteNoMock:
            pass

        with self.assertRaises(ErrorPuenteSDK):
            PuenteSDKMockV2(
                cliente_id=3,
                contexto=self.contexto,
                cliente_mock=ClienteNoMock()
            )

    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_call_id_repetido(self, ejecutar):

        self.cliente.responses.create.side_effect = [
            respuesta_llamadas([
                ("consultar_deuda", "duplicado")
            ]),
            respuesta_llamadas([
                ("consultar_deuda", "duplicado")
            ])
        ]

        ejecutar.return_value = json.dumps({
            "ok": True,
            "herramienta": "consultar_deuda",
            "datos": {}
        })

        with self.assertRaises(ErrorPuenteSDK):
            self.puente.procesar(
                "Consulta de prueba"
            )

        self.assertEqual(
            ejecutar.call_count,
            1
        )

    def test_sesion_ajena_bloqueada(self):

        self.contexto["cliente_sesion_id"] = 8

        with self.assertRaises(Exception):
            self.puente.procesar(
                "¿Cuánto debo?"
            )

        self.cliente.responses.create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
