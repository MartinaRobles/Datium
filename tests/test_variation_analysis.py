
import unittest
from datetime import date
from unittest.mock import patch

from modules.variation_analysis import responder_variacion


def datos_simulados(diferencia):

    return {
        "disponible": True,
        "actual": {
            "inicio": date(2026, 11, 9),
            "fin": date(2026, 11, 16),
            "litros": 3000
        },
        "anterior": {
            "inicio": date(2026, 11, 2),
            "fin": date(2026, 11, 9),
            "litros": 2800
        },
        "promedio_actual": 400 + diferencia,
        "promedio_anterior": 400,
        "diferencia_diaria": diferencia,
        "porcentaje": diferencia / 400 * 100,
        "hora_mayor_aumento": 3,
        "cambio_hora": 5,
        "nocturno_actual": 100,
        "nocturno_anterior": 80
    }


class PruebasVariaciones(unittest.TestCase):

    @patch("modules.variation_analysis.analizar_variacion")
    def test_aumento(self, mock_analisis):

        mock_analisis.return_value = datos_simulados(50)

        respuesta = responder_variacion(3, "semana")

        self.assertIn("aumentó", respuesta)
        self.assertIn("mayor uso", respuesta)

    @patch("modules.variation_analysis.analizar_variacion")
    def test_disminucion(self, mock_analisis):

        mock_analisis.return_value = datos_simulados(-50)

        respuesta = responder_variacion(3, "semana")

        self.assertIn("disminuyó", respuesta)
        self.assertIn("menor consumo", respuesta)
        self.assertNotIn("posible fuga", respuesta)
        self.assertNotIn("mayor uso", respuesta)

    @patch("modules.variation_analysis.analizar_variacion")
    def test_consumo_estable(self, mock_analisis):

        mock_analisis.return_value = datos_simulados(0)

        respuesta = responder_variacion(3, "semana")

        self.assertIn("estable", respuesta)
        self.assertNotIn("posible fuga", respuesta)


if __name__ == "__main__":
    unittest.main()
