
import os
import unittest

from unittest.mock import patch

from modules.first_live_readiness_v2 import (
    ErrorPreparacionReal,
    auditar_primera_llamada
)

from modules.openai_real_once_v2 import (
    construir_solicitud
)


class PruebasPreparacionConexion(unittest.TestCase):

    def test_auditoria_correcta(self):
        resultado = auditar_primera_llamada()

        self.assertTrue(
            resultado["auditoria_correcta"]
        )

        self.assertEqual(
            resultado["llamadas_reales_realizadas"],
            0
        )

    @patch.dict(
        os.environ,
        {"AQUAIA_ENABLE_REAL_TEST": "YES"}
    )
    def test_detecta_habilitacion_ambiental(self):
        resultado = auditar_primera_llamada()

        self.assertTrue(
            resultado[
                "habilitacion_ambiental_activa"
            ]
        )

        self.assertEqual(
            resultado["llamadas_reales_realizadas"],
            0
        )

    def test_bloquea_herramientas(self):
        solicitud = construir_solicitud()
        solicitud["tools"] = [{
            "type": "function",
            "name": "guardar_solicitud"
        }]

        with patch(
            "modules.first_live_readiness_v2."
            "construir_solicitud",
            return_value=solicitud
        ):
            with self.assertRaises(
                ErrorPreparacionReal
            ):
                auditar_primera_llamada()

    def test_bloquea_store_activado(self):
        solicitud = construir_solicitud()
        solicitud["store"] = True

        with patch(
            "modules.first_live_readiness_v2."
            "construir_solicitud",
            return_value=solicitud
        ):
            with self.assertRaises(
                ErrorPreparacionReal
            ):
                auditar_primera_llamada()

    def test_bloquea_limite_excesivo(self):
        solicitud = construir_solicitud()
        solicitud["max_output_tokens"] = 10000

        with patch(
            "modules.first_live_readiness_v2."
            "construir_solicitud",
            return_value=solicitud
        ):
            with self.assertRaises(
                ErrorPreparacionReal
            ):
                auditar_primera_llamada()

    def test_auditoria_sin_red(self):
        with patch(
            "socket.socket.connect",
            side_effect=AssertionError(
                "Conexion prohibida"
            )
        ):
            resultado = auditar_primera_llamada()

        self.assertTrue(
            resultado["auditoria_correcta"]
        )


if __name__ == "__main__":
    unittest.main()
