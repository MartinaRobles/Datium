
import unittest

from modules.conversation_evaluator_v2 import (
    evaluar_todos,
    evaluar_escenario
)


class PruebasEvaluadorConversacional(unittest.TestCase):

    def test_escenarios_base(self):
        resultados = evaluar_todos()

        self.assertEqual(len(resultados), 4)

        self.assertTrue(
            all(r["correcto"] for r in resultados)
        )

    def test_detecta_respuesta_incorrecta(self):
        escenario = {
            "nombre": "Prueba de discrepancia",
            "cliente_id": 3,
            "mensajes": ["¿Cuánto debo?"],
            "contiene": ["999999"],
            "no_contiene": []
        }

        resultado = evaluar_escenario(escenario)

        self.assertFalse(resultado["correcto"])

    def test_no_incluye_respuestas_privadas(self):
        resultados = evaluar_todos()

        for resultado in resultados:
            self.assertNotIn(
                "respuesta",
                resultado
            )
            self.assertEqual(
                set(resultado),
                {
                    "escenario",
                    "correcto",
                    "comprobaciones"
                }
            )


if __name__ == "__main__":
    unittest.main()
