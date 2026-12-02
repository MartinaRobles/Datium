
import unittest
from unittest.mock import patch

from modules.local_complaint_flow_v2 import (
    procesar_reclamo_local
)


class PruebasFlujoConversacional(unittest.TestCase):


    @patch(
        "modules.local_complaint_flow_v2."
        "consultar_operacion"
    )
    @patch(
        "modules.local_complaint_flow_v2."
        "guardar_solicitud_segura"
    )
    def test_recuperar_registro_confirmado(
        self,
        guardar,
        consultar
    ):
        guardar.side_effect = RuntimeError(
            "Error de respuesta simulado"
        )

        consultar.return_value = {
            "solicitud_id": 25,
            "registrada": True
        }

        self.preparar_reclamo()
        self.enviar("confirmar")

        respuesta = self.enviar(
            "verificar registro"
        )

        self.assertIn("#25", respuesta)
        self.assertIsNone(
            self.contexto["flujo_reclamo"]
        )

    @patch(
        "modules.local_complaint_flow_v2."
        "consultar_operacion"
    )
    @patch(
        "modules.local_complaint_flow_v2."
        "guardar_solicitud_segura"
    )
    def test_cancelar_registro_ya_guardado(
        self,
        guardar,
        consultar
    ):
        guardar.side_effect = RuntimeError(
            "Error de respuesta simulado"
        )

        consultar.return_value = {
            "solicitud_id": 25,
            "registrada": True
        }

        self.preparar_reclamo()
        self.enviar("confirmar")

        respuesta = self.enviar("cancelar")

        self.assertIn("#25", respuesta)
        self.assertNotIn(
            "No registré ninguna solicitud",
            respuesta
        )

    @patch(
        "modules.local_complaint_flow_v2."
        "consultar_operacion"
    )
    @patch(
        "modules.local_complaint_flow_v2."
        "guardar_solicitud_segura"
    )
    def test_no_perder_token_si_falla_verificacion(
        self,
        guardar,
        consultar
    ):
        guardar.side_effect = RuntimeError(
            "Error de respuesta simulado"
        )

        consultar.side_effect = RuntimeError(
            "SQLite no disponible"
        )

        self.preparar_reclamo()
        self.enviar("confirmar")

        token_antes = (
            self.contexto["flujo_reclamo"]
            ["borrador"]["token"]
        )

        respuesta = self.enviar("cancelar")

        token_despues = (
            self.contexto["flujo_reclamo"]
            ["borrador"]["token"]
        )

        self.assertEqual(
            token_antes,
            token_despues
        )

        self.assertIn(
            "No pude verificar",
            respuesta
        )


    def setUp(self):
        self.contexto = {
            "ultimo_tema": None,
            "solicitud_consultada": None,
            "flujo_reclamo": None
        }

    def enviar(self, texto):
        return procesar_reclamo_local(
            texto, self.contexto, 3
        )

    def preparar_reclamo(self):
        self.enviar("Quiero registrar un reclamo")
        self.enviar("1")
        self.enviar(
            "Presión baja desde esta mañana"
        )
        return self.enviar("Sector ficticio de prueba")

    def test_inicio(self):
        respuesta = self.enviar(
            "Quiero registrar un reclamo"
        )
        self.assertIn("Baja presión", respuesta)
        self.assertEqual(
            self.contexto["flujo_reclamo"]["etapa"],
            "tipo"
        )

    def test_no_guarda_antes_de_confirmar(self):
        with patch(
            "modules.local_complaint_flow_v2."
            "guardar_solicitud_segura"
        ) as guardar:

            respuesta = self.preparar_reclamo()

            self.assertIn("confirmar", respuesta)
            guardar.assert_not_called()

    def test_cancelar(self):
        self.preparar_reclamo()

        respuesta = self.enviar("cancelar")

        self.assertIn("Cancelé", respuesta)
        self.assertIsNone(
            self.contexto["flujo_reclamo"]
        )

    @patch(
        "modules.local_complaint_flow_v2."
        "guardar_solicitud_segura"
    )
    def test_confirmacion_explicita(self, guardar):

        guardar.return_value = {
            "solicitud_id": 25,
            "nuevo_registro": True
        }

        self.preparar_reclamo()

        self.enviar("sí, por favor")
        guardar.assert_not_called()

        respuesta = self.enviar("confirmar")

        guardar.assert_called_once()
        self.assertIn("#25", respuesta)
        self.assertIsNone(
            self.contexto["flujo_reclamo"]
        )

    @patch(
        "modules.local_complaint_flow_v2."
        "guardar_solicitud_segura"
    )
    def test_reintento_con_mismo_token(self, guardar):

        guardar.side_effect = [
            RuntimeError("Falla simulada"),
            {
                "solicitud_id": 25,
                "nuevo_registro": False
            }
        ]

        self.preparar_reclamo()

        primer_token = (
            self.contexto["flujo_reclamo"]
            ["borrador"]["token"]
        )

        self.enviar("confirmar")

        token_reintento = (
            self.contexto["flujo_reclamo"]
            ["borrador"]["token"]
        )

        respuesta = self.enviar("confirmar")

        self.assertEqual(
            primer_token,
            token_reintento
        )
        self.assertIn("#25", respuesta)
        self.assertEqual(guardar.call_count, 2)


if __name__ == "__main__":
    unittest.main()
