
import unittest

from modules.complaint_draft_v2 import (
    crear_borrador,
    confirmar_borrador,
    cancelar_borrador
)


class PruebasBorradorV2(unittest.TestCase):

    def crear_ejemplo(self):
        return crear_borrador(
            "Baja presión",
            "Baja presión durante la mañana",
            "Sector ficticio de prueba"
        )

    def test_borrador_pendiente(self):
        borrador = self.crear_ejemplo()

        self.assertEqual(
            borrador["estado"],
            "pendiente_confirmacion"
        )
        self.assertTrue(borrador["token"])

    def test_confirmacion(self):
        borrador = self.crear_ejemplo()

        confirmar_borrador(borrador)

        self.assertEqual(
            borrador["estado"],
            "confirmado_sin_guardar"
        )

    def test_no_confirmar_dos_veces(self):
        borrador = self.crear_ejemplo()

        confirmar_borrador(borrador)

        with self.assertRaises(ValueError):
            confirmar_borrador(borrador)

    def test_cancelacion(self):
        borrador = self.crear_ejemplo()

        cancelar_borrador(borrador)

        self.assertEqual(
            borrador["estado"],
            "cancelado"
        )

        with self.assertRaises(ValueError):
            confirmar_borrador(borrador)

    def test_descripcion_demasiado_corta(self):
        with self.assertRaises(ValueError):
            crear_borrador(
                "Baja presión",
                "Agua",
                "Sector de prueba"
            )


if __name__ == "__main__":
    unittest.main()
