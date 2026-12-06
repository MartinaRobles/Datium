
import unittest

from modules.draft_manager_v2 import (
    verificar_disponibilidad,
    preparar_borrador_compartido
)


class PruebasGestorBorradores(unittest.TestCase):

    def test_disponible(self):
        self.assertTrue(
            verificar_disponibilidad(None, None)
        )

    def test_bloquea_borrador_existente(self):
        with self.assertRaises(ValueError):
            verificar_disponibilidad(
                {"estado": "pendiente_confirmacion"},
                None
            )

    def test_bloquea_conversacion_activa(self):
        with self.assertRaises(ValueError):
            verificar_disponibilidad(
                None,
                {"etapa": "descripcion"}
            )

    def test_prepara_sin_confirmar(self):
        borrador = preparar_borrador_compartido(
            tipo="Baja presión",
            descripcion=(
                "Baja presión durante la mañana"
            ),
            ubicacion="Sector ficticio de prueba"
        )

        self.assertEqual(
            borrador["estado"],
            "pendiente_confirmacion"
        )
        self.assertTrue(borrador["token"])


if __name__ == "__main__":
    unittest.main()
