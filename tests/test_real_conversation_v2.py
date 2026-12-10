import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules.real_conversation_v2 import (
    ErrorMotorReal,
    FALLO_SEGURO,
    MotorOpenAIRealV2,
    crear_motor_real_autorizado,
)


def respuesta(texto="", llamadas=None, estado="completed"):
    return SimpleNamespace(
        status=estado,
        output=[] if llamadas is None else llamadas,
        output_text=texto,
    )


def llamada(nombre, identificador="call_1", argumentos="{}"):
    return {
        "type": "function_call",
        "name": nombre,
        "call_id": identificador,
        "arguments": argumentos,
    }


def motor(con_retorno):
    sdk = Mock()
    sdk.responses.create.side_effect = con_retorno
    instancia = MotorOpenAIRealV2(3, {}, sdk)
    return instancia, sdk


class PruebasMotorConversacionReal(unittest.TestCase):

    def test_saludo_general_sin_red(self):
        m, sdk = motor([respuesta("Hola, soy AquaIA.")])
        self.assertIn("AquaIA", m.procesar("Hola"))
        self.assertEqual(sdk.responses.create.call_count, 1)
        kwargs = sdk.responses.create.call_args.kwargs
        self.assertEqual(kwargs["model"], "gpt-5.4-mini")
        self.assertFalse(kwargs["store"])
        self.assertFalse(kwargs["parallel_tool_calls"])
        self.assertEqual(
            sorted(x["name"] for x in kwargs["tools"]),
            ["consultar_comparacion_consumo", "consultar_deuda",
             "consultar_ultimo_reclamo"]
        )

    def test_deuda_verificada_ignora_cifra_inventada(self):
        m, sdk = motor([
            respuesta(llamadas=[llamada("consultar_deuda")]),
            respuesta("Tu deuda es de $990.000 CLP."),
        ])
        texto = m.procesar("¿Cuánto debo?")
        self.assertIn("$15.000 CLP", texto)
        self.assertNotIn("990.000", texto)
        self.assertEqual(sdk.responses.create.call_count, 2)

    def test_consumo_verificado_sintetico(self):
        m, _ = motor([
            respuesta(llamadas=[llamada("consultar_comparacion_consumo")]),
            respuesta("Consumo inventado 999999 litros."),
        ])
        texto = m.procesar("¿Cómo cambió mi consumo mensual?")
        self.assertIn("3.100,00", texto)
        self.assertIn("3.300,00", texto)
        self.assertNotIn("999999", texto)

    def test_deuda_sin_herramienta_no_inventa(self):
        m, _ = motor([respuesta("Debes $990.000 CLP.")])
        texto = m.procesar("¿Cuánto debo?")
        self.assertNotIn("990.000", texto)
        self.assertIn("consulta autorizada", texto)

    def test_rechaza_herramienta_de_escritura(self):
        m, sdk = motor([
            respuesta(llamadas=[llamada("guardar_solicitud")])
        ])
        self.assertEqual(m.procesar("Registra un reclamo"), FALLO_SEGURO)
        self.assertEqual(sdk.responses.create.call_count, 1)

    def test_rechaza_cambio_de_cliente(self):
        m, _ = motor([
            respuesta(llamadas=[llamada(
                "consultar_deuda", argumentos='{"cliente_id": 8}'
            )])
        ])
        self.assertEqual(m.procesar("Mi deuda"), FALLO_SEGURO)

    def test_rechaza_cliente_no_demo(self):
        with self.assertRaises(ErrorMotorReal):
            MotorOpenAIRealV2(8, {}, Mock())

    def test_rechaza_respuesta_incompleta(self):
        m, _ = motor([respuesta(estado="incomplete")])
        self.assertEqual(m.procesar("Hola"), FALLO_SEGURO)

    def test_error_red_no_filtra_detalles(self):
        sdk = Mock()
        sdk.responses.create.side_effect = RuntimeError(
            "OPENAI_API_KEY=NO_MOSTRAR"
        )
        m = MotorOpenAIRealV2(3, {}, sdk)
        self.assertNotIn("NO_MOSTRAR", m.procesar("Hola"))

    @patch.dict(os.environ, {}, clear=True)
    def test_fabrica_bloqueada_por_defecto(self):
        fabrica = Mock()
        with self.assertRaises(ErrorMotorReal):
            crear_motor_real_autorizado(client_factory=fabrica)
        fabrica.assert_not_called()

    @patch.dict(os.environ, {
        "AQUAIA_REAL_CHAT_ENABLED": "YES",
        "AQUAIA_OPENAI_MODE": "live",
        "OPENAI_API_KEY": "SOLO_FICTICIA"
    }, clear=True)
    def test_fabrica_con_mock_sin_internet(self):
        fabrica = Mock()
        sdk = Mock()
        fabrica.return_value = sdk
        m = crear_motor_real_autorizado(client_factory=fabrica)
        self.assertIsInstance(m, MotorOpenAIRealV2)
        self.assertEqual(fabrica.call_args.kwargs["max_retries"], 0)
        self.assertEqual(fabrica.call_args.kwargs["timeout"], 12.0)
        sdk.responses.create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
