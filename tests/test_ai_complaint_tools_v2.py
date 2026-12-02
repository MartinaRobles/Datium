
import json
import unittest

from modules.ai_complaint_tools_v2 import (
    ejecutar_herramienta_reclamo
)


class PruebasHerramientasReclamos(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "v2_tool_borrador": None
        }

        self.datos = {
            "tipo": "Baja presión",
            "descripcion": (
                "Baja presión durante la mañana"
            ),
            "ubicacion": "Sector ficticio de prueba"
        }

    def ejecutar(self, nombre, datos):
        return json.loads(
            ejecutar_herramienta_reclamo(
                nombre,
                json.dumps(datos, ensure_ascii=False),
                self.contexto
            )
        )

    def test_preparar_borrador(self):

        resultado = self.ejecutar(
            "preparar_borrador_reclamo",
            self.datos
        )

        self.assertTrue(resultado["preparado"])
        self.assertFalse(resultado["registrado"])

        self.assertEqual(
            self.contexto["v2_tool_borrador"]["estado"],
            "pendiente_confirmacion"
        )

    def test_modelo_no_recibe_token(self):

        resultado = self.ejecutar(
            "preparar_borrador_reclamo",
            self.datos
        )

        self.assertNotIn("token", resultado)

        self.assertIn(
            "token",
            self.contexto["v2_tool_borrador"]
        )

    def test_no_acepta_cliente_id(self):

        datos = dict(self.datos)
        datos["cliente_id"] = 8

        resultado = self.ejecutar(
            "preparar_borrador_reclamo",
            datos
        )

        self.assertIn("error", resultado)
        self.assertIsNone(
            self.contexto["v2_tool_borrador"]
        )

    def test_no_acepta_orden_de_guardado(self):

        resultado = self.ejecutar(
            "guardar_solicitud",
            {}
        )

        self.assertIn("error", resultado)
        self.assertIsNone(
            self.contexto["v2_tool_borrador"]
        )

    def test_no_sobrescribe_borrador(self):

        self.ejecutar(
            "preparar_borrador_reclamo",
            self.datos
        )

        token_original = (
            self.contexto["v2_tool_borrador"]["token"]
        )

        resultado = self.ejecutar(
            "preparar_borrador_reclamo",
            self.datos
        )

        self.assertIn("error", resultado)

        self.assertEqual(
            token_original,
            self.contexto["v2_tool_borrador"]["token"]
        )

    def test_consulta_no_modifica_borrador(self):

        self.ejecutar(
            "preparar_borrador_reclamo",
            self.datos
        )

        original = dict(
            self.contexto["v2_tool_borrador"]
        )

        resultado = self.ejecutar(
            "consultar_borrador_reclamo",
            {}
        )

        self.assertTrue(resultado["existe"])
        self.assertEqual(
            original,
            self.contexto["v2_tool_borrador"]
        )


if __name__ == "__main__":
    unittest.main()
