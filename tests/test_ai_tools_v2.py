
import json
import unittest
from unittest.mock import patch

from modules.ai_tools_v2 import (
    ejecutar_herramienta_adicional
)


class PruebasHerramientasV2(unittest.TestCase):

    @patch(
        "modules.ai_tools_v2.obtener_deuda_cliente",
        return_value=15000
    )
    def test_deuda(self, mock_deuda):

        salida = ejecutar_herramienta_adicional(
            "consultar_deuda",
            "{}",
            3
        )

        datos = json.loads(salida)

        self.assertEqual(
            datos["monto_pendiente_clp"],
            15000
        )

        mock_deuda.assert_called_once_with(3)

    @patch(
        "modules.ai_tools_v2.obtener_ultima_solicitud",
        return_value=None
    )
    def test_sin_reclamos(self, mock_solicitud):

        salida = ejecutar_herramienta_adicional(
            "consultar_ultimo_reclamo",
            "{}",
            3
        )

        datos = json.loads(salida)

        self.assertFalse(datos["encontrada"])
        mock_solicitud.assert_called_once_with(3)

    def test_no_permite_cambiar_cliente(self):

        salida = ejecutar_herramienta_adicional(
            "consultar_deuda",
            '{"cliente_id": 8}',
            3
        )

        datos = json.loads(salida)

        self.assertIn("error", datos)

    def test_no_permite_funciones_desconocidas(self):

        salida = ejecutar_herramienta_adicional(
            "borrar_facturas",
            "{}",
            3
        )

        self.assertIsNone(salida)


if __name__ == "__main__":
    unittest.main()
