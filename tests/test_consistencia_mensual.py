
import unittest
from datetime import date
from unittest.mock import patch

from modules.variation_analysis import (
    responder_comparacion_consistente,
    responder_variacion
)


class PruebasConsistenciaMensual(unittest.TestCase):

    @patch("modules.variation_analysis.analizar_variacion")
    def test_total_sube_promedio_baja(self, mock_analisis):

        mock_analisis.return_value = {
            "disponible": True,
            "tipo": "mes",
            "actual": {
                "inicio": date(2026, 10, 1),
                "fin": date(2026, 11, 1),
                "litros": 9145
            },
            "anterior": {
                "inicio": date(2026, 9, 1),
                "fin": date(2026, 10, 1),
                "litros": 9000
            },
            "promedio_actual": 295,
            "promedio_anterior": 300,
            "diferencia_diaria": -5,
            "porcentaje": -1.67,
            "hora_mayor_aumento": 3,
            "cambio_hora": 0,
            "nocturno_actual": 50,
            "nocturno_anterior": 55
        }

        comparacion = responder_comparacion_consistente(
            3, "mes"
        )

        explicacion = responder_variacion(
            3, "mes"
        )

        self.assertIn("El total aumentó", comparacion)
        self.assertIn("El promedio disminuyó", comparacion)

        self.assertIn("disminuyó", explicacion)
        self.assertIn("el total aumentó", explicacion.lower())

        self.assertNotIn(
            "posible fuga",
            explicacion.lower()
        )


if __name__ == "__main__":
    unittest.main()
