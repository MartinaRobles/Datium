
import unittest

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)


class PruebasDemoAquaIA(unittest.TestCase):

    def crear_motor(self, cliente_id=3):

        return MotorMulticanalSimulado(
            cliente_id=cliente_id,
            consumption_provider=(
                proveedor_consumo_demo
            ),
            read_provider=ejecutar_lectura_demo
        )

    def test_memoria_entre_turnos(self):

        motor = self.crear_motor()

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

        self.assertNotIn(
            "Consumo total mensual",
            segunda
        )

        self.assertEqual(
            motor.contexto["numero_turno"],
            2
        )

    def test_eventos_sin_datos_privados(self):

        motor = self.crear_motor()

        respuesta = motor.procesar(
            "¿Cuánto debo?"
        )

        self.assertIn("15,000", respuesta)

        eventos = motor.eventos_herramientas

        self.assertEqual(len(eventos), 1)

        self.assertEqual(
            eventos[0]["herramienta"],
            "consultar_deuda"
        )

        self.assertEqual(
            eventos[0]["resultado"],
            "correcto"
        )

        self.assertEqual(
            set(eventos[0]),
            {"herramienta", "resultado"}
        )

    def test_borrador_no_expone_token(self):

        motor = self.crear_motor()

        respuesta = motor.procesar(
            "simular borrador"
        )

        borrador = motor.contexto.get(
            "v2_tool_borrador"
        )

        self.assertIsNotNone(borrador)

        self.assertEqual(
            borrador["estado"],
            "pendiente_confirmacion"
        )

        self.assertNotIn(
            borrador["token"],
            respuesta
        )

        self.assertNotIn(
            borrador["token"],
            str(motor.eventos_herramientas)
        )

    def test_clientes_sinteticos_separados(self):

        motor_03 = self.crear_motor(3)
        motor_08 = self.crear_motor(8)

        respuesta_03 = motor_03.procesar(
            "¿Cuánto debo?"
        )

        respuesta_08 = motor_08.procesar(
            "¿Cuánto debo?"
        )

        self.assertIn("15,000", respuesta_03)
        self.assertIn("28,000", respuesta_08)

        self.assertNotIn(
            "28,000",
            respuesta_03
        )


if __name__ == "__main__":
    unittest.main()
