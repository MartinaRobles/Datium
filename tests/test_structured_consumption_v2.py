
import unittest

from modules.synthetic_consumption_v2 import (
    obtener_lecturas_sinteticas
)
from modules.structured_consumption_v2 import (
    calcular_comparacion_estructurada,
    presentar_consumo
)


class PruebasConsumoEstructurado(unittest.TestCase):

    def setUp(self):
        self.lecturas = obtener_lecturas_sinteticas(3)

    def calcular(self, lecturas=None, cliente_id=3):
        return calcular_comparacion_estructurada(
            lecturas=(
                self.lecturas
                if lecturas is None
                else lecturas
            ),
            cliente_id=cliente_id,
            periodo_anterior="2026-10",
            periodo_actual="2026-11"
        )

    def test_total_mensual(self):
        datos = self.calcular()

        self.assertEqual(
            datos["anterior"]["total_litros"],
            3100
        )
        self.assertEqual(
            datos["actual"]["total_litros"],
            3300
        )

    def test_promedio_diario(self):
        datos = self.calcular()

        self.assertEqual(
            datos["anterior"]["promedio_diario_litros"],
            100
        )
        self.assertEqual(
            datos["actual"]["promedio_diario_litros"],
            110
        )

    def test_variaciones_diferentes(self):
        datos = self.calcular()

        self.assertEqual(
            datos["variaciones"]["total_mensual_pct"],
            6.45
        )
        self.assertEqual(
            datos["variaciones"]["promedio_diario_pct"],
            10.0
        )

    def test_respuesta_solo_promedio(self):
        datos = self.calcular()

        texto = presentar_consumo(
            datos,
            "promedio_diario"
        )

        self.assertIn("110.00", texto)
        self.assertIn("litros/día", texto)
        self.assertNotIn(
            "Consumo total mensual",
            texto
        )
        self.assertNotIn(
            "3300 litros",
            texto
        )

    def test_respuesta_solo_total(self):
        datos = self.calcular()

        texto = presentar_consumo(
            datos,
            "total_mensual"
        )

        self.assertIn("3300 litros", texto)
        self.assertNotIn(
            "Promedio diario de consumo",
            texto
        )

    def test_rechaza_mezcla_de_clientes(self):
        mezcladas = (
            self.lecturas
            + obtener_lecturas_sinteticas(8)
        )

        with self.assertRaises(ValueError):
            self.calcular(mezcladas)

    def test_rechaza_cliente_ajeno(self):
        with self.assertRaises(ValueError):
            self.calcular(
                self.lecturas,
                cliente_id=8
            )

    def test_rechaza_dia_faltante(self):
        incompletas = self.lecturas[:-1]

        with self.assertRaises(ValueError):
            self.calcular(incompletas)

    def test_rechaza_fecha_duplicada(self):
        duplicadas = (
            self.lecturas
            + [dict(self.lecturas[0])]
        )

        with self.assertRaises(ValueError):
            self.calcular(duplicadas)

    def test_rechaza_consumo_negativo(self):
        alteradas = [
            dict(lectura)
            for lectura in self.lecturas
        ]

        alteradas[0]["litros"] = -100

        with self.assertRaises(ValueError):
            self.calcular(alteradas)

    def test_rechaza_cliente_no_permitido(self):
        with self.assertRaises(ValueError):
            obtener_lecturas_sinteticas(999)


if __name__ == "__main__":
    unittest.main()
