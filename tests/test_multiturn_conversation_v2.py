
import unittest
from unittest.mock import patch

from modules.conversation_engine_v2 import (
    procesar_conversacion_local
)


class PruebasConversacionMultiturno(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "cliente_sesion_id": 3,
            "ultimo_tema": None,
            "ultima_comparacion_consumo": None,
            "solicitud_consultada": None,
            "flujo_reclamo": None,
            "borrador_interfaz": None
        }

    def enviar(self, mensaje):
        return procesar_conversacion_local(
            mensaje=mensaje,
            cliente_id=3,
            contexto=self.contexto,
            borrador_interfaz=None
        )

    @patch(
        "modules.conversation_engine_v2."
        "responder_variacion"
    )
    @patch(
        "modules.conversation_engine_v2."
        "responder_comparacion_consistente"
    )
    def test_conversacion_de_tres_turnos(
        self, comparar, explicar
    ):
        comparar.return_value = (
            "El total mensual aumentó "
            "y el promedio diario disminuyó."
        )

        explicar.return_value = (
            "El total y el promedio diario "
            "pueden evolucionar de forma distinta."
        )

        # Turno 1: consulta inicial.
        primera = self.enviar(
            "¿Cómo cambió mi consumo mensual?"
        )

        self.assertIn(
            "total mensual",
            primera
        )

        # Turno 2: pregunta de seguimiento.
        segunda = self.enviar(
            "¿Y el promedio diario?"
        )

        self.assertIn(
            "promedio diario",
            segunda
        )

        self.assertEqual(
            self.contexto[
                "ultima_comparacion_consumo"
            ]["metrica"],
            "promedio_diario"
        )

        # Turno 3: aclaración contextual.
        tercera = self.enviar(
            "¿Por qué cambió?"
        )

        self.assertIn(
            "promedio diario",
            tercera
        )

        explicar.assert_called_once_with(
            3,
            "mes"
        )

        self.assertEqual(
            comparar.call_count,
            2
        )

    @patch(
        "modules.conversation_engine_v2."
        "ejecutar_consulta"
    )
    @patch(
        "modules.conversation_engine_v2."
        "responder_comparacion_consistente"
    )
    def test_cambio_de_tema(
        self, comparar, consultar
    ):
        comparar.return_value = (
            "Comparación mensual de prueba"
        )

        consultar.return_value = {
            "monto_pendiente_clp": 12000
        }

        self.enviar(
            "¿Cómo cambió mi consumo mensual?"
        )

        segunda = self.enviar(
            "¿Cuánto debo?"
        )

        self.assertIn(
            "12.000",
            segunda
        )

        # Tras cambiar a facturación, no
        # se debe reutilizar el foco de consumo
        # para una pregunta ambigua.
        tercera = self.enviar(
            "¿Por qué cambió?"
        )

        self.assertIn(
            "todavía no interpreto",
            tercera
        )


if __name__ == "__main__":
    unittest.main()
