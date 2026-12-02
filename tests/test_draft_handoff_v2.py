
import unittest
from unittest.mock import patch

from modules.fake_model_v2 import ModeloSimulado
from modules.tool_cycle_v2 import CoordinadorHerramientas
from modules.draft_handoff_v2 import (
    transferir_borrador_herramienta
)
from modules.complaint_draft_v2 import (
    confirmar_borrador
)


class PruebasIntegracionBorradores(unittest.TestCase):

    def setUp(self):
        self.coordinador = CoordinadorHerramientas(
            ModeloSimulado()
        )

        self.coordinador.procesar(
            "Preparar reclamo ficticio"
        )

    def transferir(self, existente=None, flujo=None):
        return transferir_borrador_herramienta(
            self.coordinador.contexto,
            existente,
            flujo
        )

    def test_conserva_token(self):
        original = self.coordinador.contexto[
            "v2_tool_borrador"
        ]["token"]

        borrador = self.transferir()

        self.assertEqual(
            borrador["token"],
            original
        )

    def test_no_confirma_automaticamente(self):
        borrador = self.transferir()

        self.assertEqual(
            borrador["estado"],
            "pendiente_confirmacion"
        )

    def test_no_reemplaza_borrador_existente(self):
        with self.assertRaises(ValueError):
            self.transferir(existente={"estado": "activo"})

        self.assertIsNotNone(
            self.coordinador.contexto["v2_tool_borrador"]
        )

    def test_no_interrumpe_conversacion(self):
        with self.assertRaises(ValueError):
            self.transferir(flujo={"etapa": "tipo"})

    def test_no_transfiere_dos_veces(self):
        self.transferir()

        with self.assertRaises(ValueError):
            self.transferir()

    def test_confirma_sin_guardar(self):
        borrador = self.transferir()

        with patch(
            "modules.secure_complaints_v2."
            "guardar_solicitud_segura"
        ) as guardar:

            confirmar_borrador(borrador)

            self.assertEqual(
                borrador["estado"],
                "confirmado_sin_guardar"
            )

            guardar.assert_not_called()

    def test_rechaza_borrador_alterado(self):
        self.coordinador.contexto[
            "v2_tool_borrador"
        ]["tipo"] = "Tipo no autorizado"

        with self.assertRaises(ValueError):
            self.transferir()


if __name__ == "__main__":
    unittest.main()
