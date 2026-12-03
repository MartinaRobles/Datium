
import json

from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.openai_sdk_mock_bridge_v2 import (
    PuenteSDKMockV2
)


def main():

    cliente = Mock()

    cliente.responses.create.side_effect = [
        SimpleNamespace(
            output=[
                {
                    "type": "function_call",
                    "name": "consultar_deuda",
                    "arguments": "{}",
                    "call_id": "demo_deuda"
                },
                {
                    "type": "function_call",
                    "name": (
                        "consultar_comparacion_consumo"
                    ),
                    "arguments": "{}",
                    "call_id": "demo_consumo"
                }
            ],
            output_text=""
        ),
        SimpleNamespace(
            output=[{
                "type": "message",
                "role": "assistant"
            }],
            output_text=(
                "En esta simulación, tu deuda "
                "ficticia es $15.000 CLP y "
                "el consumo promedio aumentó."
            )
        )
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

    respuestas_ficticias = [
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
                "metricas": {
                    "ejemplo": "datos sinteticos"
                }
            }
        })
    ]

    with patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada",
        side_effect=respuestas_ficticias
    ):

        pregunta = (
            "¿Cuánto debo y cómo cambió "
            "mi consumo mensual?"
        )

        respuesta = puente.procesar(pregunta)

    print("\nAQUAIA V2 - SDK MOCK")
    print("Cliente:", pregunta)
    print("AquaIA:", respuesta)

    print("\nHerramientas utilizadas:")

    for evento in puente.eventos:
        print(
            "-",
            evento["herramienta"],
            ":",
            evento["resultado"]
        )

    print("\nLlamadas SDK simuladas:",
          cliente.responses.create.call_count)

    print("OpenAI real: NO UTILIZADO")


if __name__ == "__main__":
    main()
