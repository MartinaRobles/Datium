
import unittest
from unittest.mock import patch

from modules.conversation_quality_v2 import (
    ESCENARIOS_CALIDAD,
    crear_motor_calidad,
    comprobar_respuesta,
    evaluar_escenario_calidad,
    evaluar_calidad
)


class PruebasCalidadConversacional(unittest.TestCase):

    def test_nueve_escenarios(self):
        self.assertEqual(
            len(ESCENARIOS_CALIDAD),
            9
        )

        resultados = evaluar_calidad()

        fallidos = [
            r["escenario"]
            for r in resultados
            if not r["aprobado"]
        ]

        self.assertEqual(fallidos, [])

    def test_dos_motores_evaluados(self):
        resultados = evaluar_calidad()

        modos = {
            r["modo"]
            for r in resultados
        }

        self.assertEqual(
            modos,
            {"offline", "mock"}
        )

    def test_detecta_cifra_incorrecta(self):
        escenario = {
            "nombre": "Prueba de error",
            "modo": "mock",
            "mensajes": ["¿Cuánto debo?"],
            "contiene": ["15.000 CLP"],
            "excluye": ["150.000 CLP"]
        }

        comprobaciones = comprobar_respuesta(
            "Tu deuda es $150.000 CLP.",
            escenario
        )

        self.assertFalse(
            all(
                c["correcto"]
                for c in comprobaciones
            )
        )

    def test_aislamiento_de_evaluaciones(self):
        escenario = {
            "nombre": "Evaluacion aislada",
            "modo": "offline",
            "mensajes": ["¿Cuánto debo?"],
            "contiene": ["15,000"],
            "excluye": ["28,000"]
        }

        primera = evaluar_escenario_calidad(
            escenario
        )

        segunda = evaluar_escenario_calidad(
            escenario
        )

        self.assertTrue(primera["aprobado"])
        self.assertTrue(segunda["aprobado"])

        motor_a = crear_motor_calidad(
            "offline"
        )
        motor_b = crear_motor_calidad(
            "offline"
        )

        self.assertIsNot(motor_a, motor_b)

    def test_resultados_sin_respuestas_completas(self):
        resultados = evaluar_calidad()

        for item in resultados:
            self.assertEqual(
                set(item),
                {
                    "escenario",
                    "modo",
                    "aprobado",
                    "comprobaciones"
                }
            )

            self.assertNotIn(
                "respuesta",
                item
            )

            self.assertNotIn(
                "historial",
                item
            )

    def test_evaluacion_sin_conexion_externa(self):
        # Bloqueamos conexiones salientes
        # durante toda la evaluacion.
        with patch(
            "socket.socket.connect",
            side_effect=AssertionError(
                "Conexion de red no permitida"
            )
        ):
            resultados = evaluar_calidad()

        self.assertEqual(
            len(resultados),
            9
        )

        self.assertTrue(
            all(r["aprobado"] for r in resultados)
        )


if __name__ == "__main__":
    unittest.main()
