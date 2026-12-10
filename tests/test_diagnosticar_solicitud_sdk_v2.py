import unittest
from unittest.mock import patch

from diagnosticar_solicitud_sdk_v2 import comprobar_serializacion_sdk


class PruebasSerializacionSDKLocal(unittest.TestCase):
    def test_solicitud_sdk_interceptada_sin_red(self):
        with patch(
            "socket.socket.connect",
            side_effect=AssertionError("No se permite Internet"),
        ):
            resultado = comprobar_serializacion_sdk()
        self.assertTrue(resultado["correcto"], resultado["motivo"])
        self.assertEqual(resultado["peticiones_interceptadas"], 1)
        self.assertEqual(resultado["red"], 0)

    def test_no_necesita_clave_real(self):
        with patch.dict("os.environ", {
            "OPENAI_API_KEY": "",
            "AQUAIA_ENABLE_REAL_TEST": "NO",
            "AQUAIA_REAL_CHAT_ENABLED": "NO",
        }):
            resultado = comprobar_serializacion_sdk()
        self.assertTrue(resultado["correcto"], resultado["motivo"])


if __name__ == "__main__":
    unittest.main()
