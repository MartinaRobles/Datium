
import unittest
from unittest.mock import patch

from modules.conversation_engine_v2 import (
    procesar_conversacion_local
)


class PruebasMotorConversacional(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "cliente_sesion_id": 3,
            "ultimo_tema": None,
            "ultima_comparacion_consumo": None,
            "solicitud_consultada": None,
            "flujo_reclamo": None,
            "borrador_interfaz": None
        }

    def enviar(self, texto, cliente_id=3):
        return procesar_conversacion_local(
            mensaje=texto,
            cliente_id=cliente_id,
            contexto=self.contexto,
            borrador_interfaz=None
        )

    @patch(
        "modules.conversation_engine_v2."
        "ejecutar_consulta"
    )
    def test_facturacion(self, consultar):

        consultar.return_value = {
            "monto_pendiente_clp": 15000
        }

        respuesta = self.enviar("¿Cuánto debo?")

        self.assertIn("15.000", respuesta)
        self.assertEqual(
            self.contexto["ultimo_tema"],
            "facturacion"
        )

    @patch(
        "modules.conversation_engine_v2."
        "responder_comparacion_consistente"
    )
    def test_consumo(self, comparar):

        comparar.return_value = (
            "El consumo total aumentó, "
            "pero el promedio diario disminuyó."
        )

        respuesta = self.enviar(
            "¿Cómo cambió mi consumo mensual?"
        )

        self.assertIn(
            "promedio diario",
            respuesta
        )

        self.assertEqual(
            self.contexto["ultimo_tema"],
            "consumo"
        )

    @patch(
        "modules.conversation_engine_v2."
        "responder_variacion"
    )
    def test_seguimiento_consumo(self, explicar):

        explicar.return_value = (
            "El promedio diario disminuyó."
        )

        self.contexto["ultimo_tema"] = "consumo"
        self.contexto["ultima_comparacion_consumo"] = {
            "tipo": "mes"
        }

        respuesta = self.enviar(
            "¿Por qué disminuyó?"
        )

        self.assertIn(
            "disminuyó",
            respuesta
        )

    @patch(
        "modules.conversation_engine_v2."
        "ejecutar_consulta"
    )
    def test_seguimiento_reclamo(self, consultar):

        consultar.return_value = {
            "encontrada": True,
            "numero": 25,
            "tipo": "Baja presión",
            "estado": "recibida",
            "explicacion_estado": (
                "La solicitud está registrada."
            )
        }

        respuesta = self.enviar(
            "¿Cómo va mi último reclamo?"
        )

        self.assertIn("#25", respuesta)

        self.assertEqual(
            self.contexto["solicitud_consultada"],
            25
        )

    def test_bloquear_otro_cliente(self):

        respuesta = self.enviar(
            "¿Cuánto debo?",
            cliente_id=8
        )

        self.assertIn(
            "No puedo verificar la sesión",
            respuesta
        )

    @patch(
        "modules.conversation_engine_v2."
        "procesar_reclamo_local"
    )
    def test_prioridad_reclamo_activo(self, reclamo):

        reclamo.return_value = (
            "¿Dónde ocurre el problema?"
        )

        respuesta = self.enviar(
            "Sector ficticio de prueba"
        )

        self.assertIn(
            "¿Dónde ocurre",
            respuesta
        )


if __name__ == "__main__":
    unittest.main()
