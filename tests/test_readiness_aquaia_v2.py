
import json
import os
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.openai_activation_guard_v2 import (
    ActivacionOpenAIBloqueada,
    crear_puente_controlado,
    estado_activacion
)

from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)

from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)

from modules.verified_responses_v2 import (
    redactar_resultado_verificado,
    verificar_texto_sin_herramientas,
    ResultadoNoVerificable
)

from modules.verified_consumption_v2 import (
    validar_consumo_estructurado
)


def contexto_demo():
    return {
        "cliente_sesion_id": 3,
        "flujo_reclamo": None,
        "borrador_interfaz": None,
        "v2_tool_borrador": None
    }


class PruebasPreparacionAquaIA(unittest.TestCase):

    @patch.dict(
        os.environ,
        {
            "AQUAIA_OPENAI_MODE": "disabled",
            "OPENAI_API_KEY": "CLAVE_FICTICIA"
        }
    )
    def test_clave_no_activa_openai(self):
        """
        Una clave presente en el entorno
        no debe activar OpenAI.
        """
        estado = estado_activacion()

        self.assertFalse(
            estado["llamadas_reales_habilitadas"]
        )

        with self.assertRaises(
            ActivacionOpenAIBloqueada
        ):
            crear_puente_controlado(
                cliente_id=3,
                contexto=contexto_demo(),
                cliente_mock=Mock()
            )

    def test_live_sigue_prohibido(self):
        with self.assertRaises(
            ActivacionOpenAIBloqueada
        ):
            crear_puente_controlado(
                cliente_id=3,
                contexto=contexto_demo(),
                cliente_mock=Mock(),
                modo="live"
            )

    def test_deuda_proviene_del_backend(self):
        """
        El verificador no acepta el monto
        inventado por el modelo.
        """
        respuesta = redactar_resultado_verificado([
            {
                "nombre": "consultar_deuda",
                "datos": {
                    "ok": True,
                    "herramienta": "consultar_deuda",
                    "datos": {
                        "monto_pendiente_clp": 15000
                    }
                }
            }
        ])

        self.assertIn(
            "$15.000 CLP",
            respuesta
        )

        self.assertNotIn(
            "$150.000",
            respuesta
        )

    def test_consumo_otro_cliente_rechazado(self):
        metricas = proveedor_consumo_demo(8)

        with self.assertRaises(
            ResultadoNoVerificable
        ):
            validar_consumo_estructurado(
                metricas,
                cliente_id_esperado=3
            )

    def test_no_afirma_registro_falso(self):
        respuesta = (
            verificar_texto_sin_herramientas(
                "Tu reclamo fue registrado "
                "correctamente."
            )
        )

        self.assertNotIn(
            "fue registrado correctamente",
            respuesta
        )

        self.assertIn(
            "No tengo una confirmación",
            respuesta
        )

    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_puente_usa_datos_sinteticos(
        self,
        despachador
    ):
        """
        Comprueba las dependencias que
        recibe el despachador desde
        el puente experimental.
        """

        cliente = Mock()

        cliente.responses.create.side_effect = [
            SimpleNamespace(
                output=[{
                    "type": "function_call",
                    "name": "consultar_deuda",
                    "arguments": "{}",
                    "call_id": "auditoria_01"
                }],
                output_text=""
            ),
            SimpleNamespace(
                output=[],
                output_text="Respuesta simulada."
            )
        ]

        despachador.return_value = json.dumps({
            "ok": True,
            "herramienta": "consultar_deuda",
            "datos": {
                "monto_pendiente_clp": 15000
            }
        })

        puente = crear_puente_controlado(
            cliente_id=3,
            contexto=contexto_demo(),
            cliente_mock=cliente,
            modo="mock"
        )

        respuesta = puente.procesar(
            "¿Cuánto debo?"
        )

        self.assertIn(
            "$15.000",
            respuesta
        )

        argumentos = despachador.call_args.kwargs

        self.assertIs(
            argumentos["read_provider"],
            ejecutar_lectura_demo
        )

        self.assertIs(
            argumentos["consumption_provider"],
            proveedor_consumo_demo
        )

        self.assertEqual(
            argumentos["cliente_id"],
            3
        )


if __name__ == "__main__":
    unittest.main()
