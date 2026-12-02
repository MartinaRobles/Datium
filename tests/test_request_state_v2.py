
import unittest

from modules.request_state_v2 import (
    obtener_estado_solicitud,
    puede_crear_solicitud
)


class PruebasEstadoSolicitudes(unittest.TestCase):

    def test_sin_solicitud(self):
        estado = obtener_estado_solicitud()

        self.assertEqual(
            estado["estado"],
            "sin_solicitud"
        )
        self.assertTrue(estado["puede_reiniciar"])
        self.assertTrue(puede_crear_solicitud())

    def test_borrador_pendiente(self):
        borrador = {
            "estado": "pendiente_confirmacion",
            "token": "token-ficticio"
        }

        estado = obtener_estado_solicitud(
            borrador_interfaz=borrador
        )

        self.assertFalse(estado["puede_reiniciar"])
        self.assertFalse(
            puede_crear_solicitud(borrador, None)
        )

    def test_borrador_confirmado_sin_guardar(self):
        borrador = {
            "estado": "confirmado_sin_guardar",
            "token": "token-ficticio"
        }

        estado = obtener_estado_solicitud(
            borrador_interfaz=borrador
        )

        self.assertFalse(estado["puede_reiniciar"])

    def test_registro_pendiente(self):
        flujo = {
            "etapa": "guardado_pendiente",
            "borrador": {
                "token": "token-ficticio"
            }
        }

        estado = obtener_estado_solicitud(
            flujo_chat=flujo
        )

        self.assertEqual(
            estado["estado"],
            "guardado_pendiente"
        )
        self.assertEqual(
            estado["token"],
            "token-ficticio"
        )
        self.assertFalse(estado["puede_reiniciar"])

    def test_conflicto_doble(self):
        estado = obtener_estado_solicitud(
            borrador_interfaz={
                "estado": "pendiente_confirmacion"
            },
            flujo_chat={
                "etapa": "descripcion"
            }
        )

        self.assertEqual(
            estado["estado"],
            "conflicto"
        )
        self.assertFalse(estado["puede_reiniciar"])

    def test_registrado_puede_reiniciar(self):
        estado = obtener_estado_solicitud(
            borrador_interfaz={
                "estado": "registrado",
                "token": "token-ficticio"
            }
        )

        self.assertTrue(estado["puede_reiniciar"])


if __name__ == "__main__":
    unittest.main()
