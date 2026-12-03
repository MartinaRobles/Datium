
import os
import unittest

from unittest.mock import Mock, patch

from modules.openai_activation_guard_v2 import (
    ActivacionOpenAIBloqueada,
    crear_puente_controlado,
    modo_openai_configurado,
    estado_activacion
)


class PruebasActivacionControlada(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "cliente_sesion_id": 3,
            "flujo_reclamo": None,
            "borrador_interfaz": None,
            "v2_tool_borrador": None
        }

    @patch.dict(os.environ, {}, clear=True)
    def test_desactivado_por_defecto(self):
        self.assertEqual(
            modo_openai_configurado(),
            "disabled"
        )

    @patch.dict(
        os.environ,
        {"AQUAIA_OPENAI_MODE": "live"}
    )
    def test_rechaza_live(self):
        with self.assertRaises(
            ActivacionOpenAIBloqueada
        ):
            crear_puente_controlado(
                cliente_id=3,
                contexto=self.contexto,
                cliente_mock=Mock()
            )

    def test_disabled_no_utiliza_mock(self):
        cliente = Mock()

        with self.assertRaises(
            ActivacionOpenAIBloqueada
        ):
            crear_puente_controlado(
                cliente_id=3,
                contexto=self.contexto,
                cliente_mock=cliente,
                modo="disabled"
            )

        cliente.responses.create.assert_not_called()

    def test_mock_permitido_explicitamente(self):
        cliente = Mock()

        puente = crear_puente_controlado(
            cliente_id=3,
            contexto=self.contexto,
            cliente_mock=cliente,
            modo="mock"
        )

        self.assertEqual(
            puente.cliente_id,
            3
        )

        cliente.responses.create.assert_not_called()

    def test_rechaza_objeto_no_mock(self):

        class ClienteExterno:
            pass

        with self.assertRaises(
            ActivacionOpenAIBloqueada
        ):
            crear_puente_controlado(
                cliente_id=3,
                contexto=self.contexto,
                cliente_mock=ClienteExterno(),
                modo="mock"
            )

    @patch.dict(os.environ, {
        "OPENAI_API_KEY": "clave_ficticia",
        "AQUAIA_OPENAI_MODE": "disabled"
    })
    def test_api_key_no_activa_conexion(self):
        estado = estado_activacion()

        self.assertFalse(
            estado["llamadas_reales_habilitadas"]
        )

        with self.assertRaises(
            ActivacionOpenAIBloqueada
        ):
            crear_puente_controlado(
                cliente_id=3,
                contexto=self.contexto,
                cliente_mock=Mock()
            )


    @patch(
        "modules.openai_sdk_mock_bridge_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_puente_usa_proveedores_sinteticos(
        self,
        despachador
    ):
        import json
        from types import SimpleNamespace

        from modules.demo_read_tools_v2 import (
            ejecutar_lectura_demo
        )
        from modules.demo_consumption_provider_v2 import (
            proveedor_consumo_demo
        )

        cliente = Mock()

        cliente.responses.create.side_effect = [
            SimpleNamespace(
                output=[{
                    "type": "function_call",
                    "name": "consultar_deuda",
                    "arguments": "{}",
                    "call_id": "lectura_demo"
                }],
                output_text=""
            ),
            SimpleNamespace(
                output=[],
                output_text=(
                    "Consulta ficticia completada."
                )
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
            contexto=self.contexto,
            cliente_mock=cliente,
            modo="mock"
        )

        puente.procesar("¿Cuánto debo?")

        self.assertEqual(
            despachador.call_count,
            1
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
