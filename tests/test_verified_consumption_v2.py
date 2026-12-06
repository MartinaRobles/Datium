
import copy
import unittest

from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.verified_consumption_v2 import (
    validar_consumo_estructurado,
    redactar_consumo_verificado
)
from modules.verified_responses_v2 import (
    ResultadoNoVerificable,
    redactar_resultado_verificado
)


class PruebasConsumoVerificado(unittest.TestCase):

    def setUp(self):
        self.metricas = proveedor_consumo_demo(3)

    def test_consumo_cliente_03(self):
        resultado = validar_consumo_estructurado(
            self.metricas,
            cliente_id_esperado=3
        )

        self.assertAlmostEqual(
            resultado["anterior"]["total"],
            3100
        )
        self.assertAlmostEqual(
            resultado["actual"]["total"],
            3300
        )
        self.assertAlmostEqual(
            resultado["anterior"]["promedio"],
            100
        )
        self.assertAlmostEqual(
            resultado["actual"]["promedio"],
            110
        )

    def test_porcentajes_correctos(self):
        resultado = validar_consumo_estructurado(
            self.metricas,
            3
        )

        self.assertAlmostEqual(
            resultado["variacion_total"],
            (3300 - 3100) / 3100 * 100,
            places=5
        )
        self.assertAlmostEqual(
            resultado["variacion_promedio"],
            10.0,
            places=5
        )

        self.assertNotAlmostEqual(
            resultado["variacion_total"],
            resultado["variacion_promedio"]
        )

    def test_rechaza_otro_cliente(self):
        with self.assertRaises(
            ResultadoNoVerificable
        ):
            validar_consumo_estructurado(
                self.metricas,
                8
            )

    def test_rechaza_dias_incorrectos(self):
        datos = copy.deepcopy(self.metricas)
        datos["anterior"]["dias"] = 30

        with self.assertRaises(
            ResultadoNoVerificable
        ):
            validar_consumo_estructurado(
                datos,
                3
            )

    def test_rechaza_promedio_falso(self):
        datos = copy.deepcopy(self.metricas)

        datos["actual"][
            "promedio_diario_litros"
        ] = 999

        with self.assertRaises(
            ResultadoNoVerificable
        ):
            validar_consumo_estructurado(
                datos,
                3
            )

    def test_rechaza_variacion_inventada(self):
        datos = copy.deepcopy(self.metricas)

        datos["variaciones"][
            "total_mensual_pct"
        ] = 500

        with self.assertRaises(
            ResultadoNoVerificable
        ):
            validar_consumo_estructurado(
                datos,
                3
            )

    def test_redacta_cifras_verificadas(self):
        texto = redactar_consumo_verificado(
            self.metricas,
            3
        )

        self.assertIn("3.100,00", texto)
        self.assertIn("3.300,00", texto)
        self.assertIn("100,00", texto)
        self.assertIn("110,00", texto)
        self.assertIn("+6,45%", texto)
        self.assertIn("+10,00%", texto)

    def test_integracion_verificador_general(self):
        resultado = {
            "nombre": (
                "consultar_comparacion_consumo"
            ),
            "datos": {
                "ok": True,
                "herramienta": (
                    "consultar_comparacion_consumo"
                ),
                "datos": {
                    "periodo": "mes",
                    "metricas": self.metricas
                }
            }
        }

        texto = redactar_resultado_verificado(
            [resultado],
            cliente_id_esperado=3
        )

        self.assertIn("3.100,00", texto)
        self.assertIn("3.300,00", texto)

        with self.assertRaises(
            ResultadoNoVerificable
        ):
            redactar_resultado_verificado(
                [resultado],
                cliente_id_esperado=8
            )


if __name__ == "__main__":
    unittest.main()
