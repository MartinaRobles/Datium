
import unittest

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.synthetic_consumption_v2 import (
    obtener_lecturas_sinteticas
)
from modules.structured_consumption_v2 import (
    calcular_comparacion_estructurada
)


def proveedor_sintetico(cliente_id):
    lecturas = obtener_lecturas_sinteticas(
        cliente_id
    )

    return calcular_comparacion_estructurada(
        lecturas=lecturas,
        cliente_id=cliente_id,
        periodo_anterior="2026-10",
        periodo_actual="2026-11"
    )


class PruebasMotorEstructurado(unittest.TestCase):

    def test_respuesta_promedio_especifica(self):

        motor = MotorMulticanalSimulado(
            cliente_id=3,
            consumption_provider=proveedor_sintetico
        )

        primera = motor.procesar(
            "¿Cómo cambió mi consumo mensual?"
        )

        segunda = motor.procesar(
            "¿Y el promedio diario?"
        )

        self.assertIn(
            "Consumo total mensual",
            primera
        )

        self.assertIn(
            "Promedio diario de consumo",
            segunda
        )

        self.assertIn(
            "110.00",
            segunda
        )

        self.assertNotIn(
            "Consumo total mensual",
            segunda
        )

        self.assertNotIn(
            "3300 litros",
            segunda
        )

    def test_cliente_08_tiene_sus_datos(self):

        motor = MotorMulticanalSimulado(
            cliente_id=8,
            consumption_provider=proveedor_sintetico
        )

        respuesta = motor.procesar(
            "¿Y el promedio diario?"
        )

        self.assertIn(
            "150.00",
            respuesta
        )

        self.assertNotIn(
            "110.00",
            respuesta
        )

    def test_proveedor_ajeno_es_rechazado(self):

        def proveedor_incorrecto(cliente_id):
            return proveedor_sintetico(8)

        motor = MotorMulticanalSimulado(
            cliente_id=3,
            consumption_provider=proveedor_incorrecto
        )

        respuesta = motor.procesar(
            "¿Cómo cambió mi consumo mensual?"
        )

        self.assertIn(
            "No pude completar",
            respuesta
        )

        self.assertNotIn(
            "150.00",
            respuesta
        )


if __name__ == "__main__":
    unittest.main()
