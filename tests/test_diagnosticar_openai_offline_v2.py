import os
import unittest
from unittest.mock import patch

from diagnosticar_openai_offline_v2 import diagnosticar
from modules.openai_real_once_v2 import clasificar_error_sdk


class PruebasDiagnosticoOffline(unittest.TestCase):
    def test_http_401_realmente_indica_auth(self):
        e = RuntimeError("sensible")
        e.status_code = 401
        self.assertEqual(clasificar_error_sdk(e), "autenticacion_o_permisos")

    def test_http_404_modelo_o_solicitud(self):
        e = RuntimeError("sensible")
        e.status_code = 404
        self.assertEqual(clasificar_error_sdk(e), "solicitud_o_modelo_no_admitido")

    def test_timeout_sdk(self):
        class APITimeoutError(Exception):
            pass
        self.assertEqual(
            clasificar_error_sdk(APITimeoutError("no imprimir")),
            "tiempo_de_espera_agotado"
        )

    def test_error_tls_proxy(self):
        class APIConnectionError(Exception):
            pass
        self.assertEqual(
            clasificar_error_sdk(APIConnectionError("secreto")),
            "conexion_tls_proxy_o_dns"
        )

    def test_import_error(self):
        self.assertEqual(
            clasificar_error_sdk(ModuleNotFoundError("sdk")),
            "dependencia_sdk_faltante"
        )

    def test_sin_clave_y_sin_red(self):
        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "CLAVE_SECRETA_NUNCA_MOSTRAR",
            "HTTPS_PROXY": "http://proxy-secreto.invalido",
            "AQUAIA_ENABLE_REAL_TEST": "NO",
        }, clear=True):
            with patch("socket.socket.connect", side_effect=AssertionError("red")):
                salida = diagnosticar()
        self.assertEqual(salida["peticiones_realizadas_por_diagnostico"], 0)
        self.assertTrue(salida["proxy_configurado"])
        self.assertNotIn("CLAVE_SECRETA", str(salida))
        self.assertNotIn("proxy-secreto", str(salida))


if __name__ == "__main__":
    unittest.main()
