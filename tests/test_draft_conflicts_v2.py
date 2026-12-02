
import unittest
from unittest.mock import patch

from modules.complaint_draft_v2 import (
    crear_borrador
)
from modules.local_complaint_flow_v2 import (
    procesar_reclamo_local
)
from modules.draft_manager_v2 import (
    preparar_borrador_compartido
)


class PruebasConflictosBorradores(unittest.TestCase):

    def setUp(self):

        self.contexto = {
            "ultimo_tema": None,
            "solicitud_consultada": None,
            "flujo_reclamo": None
        }

        self.borrador = crear_borrador(
            "Baja presión",
            "Baja presión durante la mañana",
            "Sector ficticio de prueba"
        )

    def enviar(self, mensaje, borrador=None):

        return procesar_reclamo_local(
            mensaje=mensaje,
            contexto=self.contexto,
            cliente_id=3,
            borrador_interfaz=borrador
        )

    def test_no_inicia_chat_con_formulario_activo(self):

        respuesta = self.enviar(
            "Quiero registrar un reclamo",
            self.borrador
        )

        self.assertIn(
            "Ya tienes una solicitud",
            respuesta
        )

        self.assertIsNone(
            self.contexto["flujo_reclamo"]
        )

    def test_no_inicia_chat_con_borrador_confirmado(self):

        self.borrador["estado"] = (
            "confirmado_sin_guardar"
        )

        respuesta = self.enviar(
            "Registrar un reclamo",
            self.borrador
        )

        self.assertIn(
            "termina o cancela",
            respuesta
        )

    def test_inicia_chat_sin_borrador(self):

        respuesta = self.enviar(
            "Quiero registrar un reclamo"
        )

        self.assertIn("Baja presión", respuesta)

        self.assertEqual(
            self.contexto["flujo_reclamo"]["etapa"],
            "tipo"
        )

    def test_formulario_bloqueado_con_chat_activo(self):

        self.enviar("Quiero registrar un reclamo")

        with self.assertRaises(ValueError):

            preparar_borrador_compartido(
                tipo="Baja presión",
                descripcion=(
                    "Problema ficticio de presión"
                ),
                ubicacion="Sector de prueba",
                flujo_actual=(
                    self.contexto["flujo_reclamo"]
                )
            )

    @patch(
        "modules.local_complaint_flow_v2."
        "guardar_solicitud_segura"
    )
    def test_no_guarda_al_bloquear_chat(self, guardar):

        self.enviar(
            "Quiero registrar un reclamo",
            self.borrador
        )

        guardar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
