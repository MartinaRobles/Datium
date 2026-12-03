
import unittest

from modules.dialogue_followups_v2 import (
    resolver_seguimiento
)
from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)


def crear_motor():
    return MotorMulticanalSimulado(
        cliente_id=3,
        consumption_provider=proveedor_consumo_demo,
        read_provider=ejecutar_lectura_demo
    )


class PruebasSeguimientoNatural(unittest.TestCase):

    def test_sin_oferta_no_interpreta_si(self):
        mensaje, utilizada = resolver_seguimiento(
            "Sí, por favor",
            {"ultimo_tema": "consumo"}
        )

        self.assertFalse(utilizada)
        self.assertEqual(mensaje, "Sí, por favor")

    def test_oferta_permite_confirmacion(self):
        mensaje, utilizada = resolver_seguimiento(
            "Sí, por favor.",
            {
                "ultimo_tema": "consumo",
                "oferta_pendiente": "promedio_diario"
            }
        )

        self.assertTrue(utilizada)
        self.assertEqual(
            mensaje,
            "promedio diario"
        )

    def test_no_confirma_reclamo_activo(self):
        mensaje, utilizada = resolver_seguimiento(
            "Sí, por favor",
            {
                "ultimo_tema": "consumo",
                "oferta_pendiente": "promedio_diario",
                "v2_tool_borrador": {
                    "estado": "pendiente_confirmacion"
                }
            }
        )

        self.assertFalse(utilizada)
        self.assertEqual(mensaje, "Sí, por favor")

    def test_sinonimo_deuda(self):
        mensaje, _ = resolver_seguimiento(
            "¿Cuánto tengo pendiente?",
            {}
        )

        self.assertEqual(mensaje, "cuanto debo")

    def test_sinonimo_promedio(self):
        mensaje, _ = resolver_seguimiento(
            "¿Y el promedio por día?",
            {"ultimo_tema": "consumo"}
        )

        self.assertEqual(
            mensaje,
            "promedio diario"
        )

    def test_conversacion_si_por_favor(self):
        motor = crear_motor()

        primera = motor.procesar(
            "¿Cómo estuvo mi consumo mensual?"
        )

        self.assertIn(
            "Si quieres",
            primera
        )

        segunda = motor.procesar(
            "Sí, por favor"
        )

        self.assertIn(
            "Promedio diario de consumo",
            segunda
        )

        self.assertNotIn(
            "Consumo total mensual",
            segunda
        )

        self.assertIsNone(
            motor.contexto["oferta_pendiente"]
        )

    def test_no_repite_oferta_ya_utilizada(self):
        motor = crear_motor()

        motor.procesar(
            "¿Cómo cambió mi consumo mensual?"
        )

        motor.procesar("Sí, por favor")

        tercera = motor.procesar(
            "Sí, por favor"
        )

        self.assertNotIn(
            "Promedio diario de consumo",
            tercera
        )

    def test_cambio_tema_descarta_oferta(self):
        motor = crear_motor()

        motor.procesar(
            "¿Cómo cambió mi consumo mensual?"
        )

        respuesta = motor.procesar(
            "¿Cuánto tengo pendiente?"
        )

        self.assertIn("15,000", respuesta)

        self.assertIsNone(
            motor.contexto["oferta_pendiente"]
        )

        siguiente = motor.procesar(
            "Sí, por favor"
        )

        self.assertNotIn(
            "Promedio diario de consumo",
            siguiente
        )


if __name__ == "__main__":
    unittest.main()
