
import unittest

from modules.conversation_evaluator_v2 import (
    ESCENARIOS_AMPLIADOS,
    evaluar_ampliados,
    evaluar_suite_completa
)


class PruebasEvaluacionAmpliada(unittest.TestCase):

    def test_cinco_escenarios_nuevos(self):
        self.assertEqual(
            len(ESCENARIOS_AMPLIADOS),
            5
        )

        resultados = evaluar_ampliados()

        fallidos = [
            r["escenario"]
            for r in resultados
            if not r["correcto"]
        ]

        self.assertEqual(fallidos, [])

    def test_nueve_escenarios_totales(self):
        resultados = evaluar_suite_completa()

        self.assertEqual(
            len(resultados),
            9
        )

        self.assertTrue(
            all(r["correcto"] for r in resultados)
        )

    def test_no_incluye_textos_de_respuesta(self):
        resultados = evaluar_suite_completa()

        for resultado in resultados:
            self.assertEqual(
                set(resultado),
                {
                    "escenario",
                    "correcto",
                    "comprobaciones"
                }
            )

    def test_escenarios_clientes_independientes(self):
        resultados = evaluar_ampliados()

        nombres = {
            r["escenario"]: r["correcto"]
            for r in resultados
        }

        self.assertTrue(
            nombres["Consumo de cliente 08"]
        )

        self.assertTrue(
            nombres[
                "Cambio de consumo a facturacion"
            ]
        )


if __name__ == "__main__":
    unittest.main()
