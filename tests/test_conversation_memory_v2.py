
import unittest

from modules.conversation_memory_v2 import (
    registrar_foco_consumo,
    interpretar_seguimiento_consumo
)


class PruebasMemoriaConversacional(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "ultimo_tema": None,
            "ultima_comparacion_consumo": None
        }

    def preparar_memoria(self):
        registrar_foco_consumo(
            self.contexto,
            periodo="mes",
            metrica="comparacion_general"
        )

    def test_guarda_memoria_estructurada(self):
        self.preparar_memoria()

        self.assertEqual(
            self.contexto["ultimo_tema"],
            "consumo"
        )

        self.assertEqual(
            self.contexto[
                "ultima_comparacion_consumo"
            ]["tipo"],
            "mes"
        )

    def test_recuerda_promedio_diario(self):
        self.preparar_memoria()

        resultado = interpretar_seguimiento_consumo(
            "¿Y el promedio diario?",
            self.contexto
        )

        self.assertEqual(
            resultado,
            "promedio_diario"
        )

    def test_recuerda_total_mensual(self):
        self.preparar_memoria()

        resultado = interpretar_seguimiento_consumo(
            "¿Y el total mensual?",
            self.contexto
        )

        self.assertEqual(
            resultado,
            "total_mensual"
        )

    def test_interpreta_aclaracion(self):
        self.preparar_memoria()

        resultado = interpretar_seguimiento_consumo(
            "¿Por qué cambió?",
            self.contexto
        )

        self.assertEqual(
            resultado,
            "explicacion"
        )

    def test_detecta_contradiccion(self):
        self.preparar_memoria()

        resultado = interpretar_seguimiento_consumo(
            "Antes dijiste algo diferente",
            self.contexto
        )

        self.assertEqual(
            resultado,
            "contradiccion"
        )

    def test_no_inventa_contexto(self):
        resultado = interpretar_seguimiento_consumo(
            "¿Y el promedio diario?",
            self.contexto
        )

        self.assertIsNone(resultado)

    def test_no_reutiliza_tema_anterior(self):
        self.preparar_memoria()

        self.contexto["ultimo_tema"] = (
            "facturacion"
        )

        resultado = interpretar_seguimiento_consumo(
            "¿Por qué cambió?",
            self.contexto
        )

        self.assertIsNone(resultado)

    def test_rechaza_periodo_no_disponible(self):
        with self.assertRaises(ValueError):
            registrar_foco_consumo(
                self.contexto,
                periodo="semana"
            )


if __name__ == "__main__":
    unittest.main()
