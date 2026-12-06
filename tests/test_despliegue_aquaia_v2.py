
import base64
import io
import os
import unittest

from unittest.mock import patch

from desplegar_aquaia_v2 import (
    ErrorDespliegue,
    crear_aplicacion_publica,
    verificar_configuracion,
)


CLAVE = "UnaClaveFicticiaLargaParaPruebas2026"
ORIGEN = "https://aquaia-demo.onrender.com"


def configuracion():
    return {
        "AQUAIA_ENV": "production",
        "AQUAIA_PUBLIC_ORIGIN": ORIGEN,
        "AQUAIA_DEMO_PASSWORD": CLAVE,
        "AQUAIA_ENABLE_REAL_TEST": "NO",
        "AQUAIA_OPENAI_MODE": "disabled",
        "PORT": "10000",
    }


class MotorFalso:
    def procesar(self, mensaje):
        return "Respuesta sintética: " + mensaje


def solicitar(
    app,
    ruta="/",
    host="aquaia-demo.onrender.com",
    autorizado=False
):
    credenciales = ""

    if autorizado:
        valor = base64.b64encode(
            ("demo:" + CLAVE).encode()
        ).decode()

        credenciales = "Basic " + valor

    entorno = {
        "REQUEST_METHOD": "GET",
        "PATH_INFO": ruta,
        "HTTP_HOST": host,
        "HTTP_AUTHORIZATION": credenciales,
        "REMOTE_ADDR": "127.0.0.1",
        "wsgi.input": io.BytesIO(b""),
        "CONTENT_LENGTH": "0",
    }

    resultado = {}

    def iniciar(estado, cabeceras):
        resultado["estado"] = estado
        resultado["cabeceras"] = dict(cabeceras)

    resultado["contenido"] = b"".join(
        app(entorno, iniciar)
    ).decode("utf-8")

    return resultado


class PruebasDespliegue(unittest.TestCase):

    def test_configuracion_valida(self):
        datos = verificar_configuracion(
            configuracion()
        )

        self.assertEqual(
            datos["port"], 10000
        )

        self.assertEqual(
            datos["origen"], ORIGEN
        )

    def test_rechaza_http(self):
        entorno = configuracion()
        entorno["AQUAIA_PUBLIC_ORIGIN"] = (
            "http://aquaia-demo.onrender.com"
        )

        with self.assertRaises(
            ErrorDespliegue
        ):
            verificar_configuracion(entorno)

    def test_rechaza_password_corta(self):
        entorno = configuracion()
        entorno["AQUAIA_DEMO_PASSWORD"] = "1234"

        with self.assertRaises(
            ErrorDespliegue
        ):
            verificar_configuracion(entorno)

    def test_rechaza_openai_real(self):
        entorno = configuracion()

        entorno["AQUAIA_ENABLE_REAL_TEST"] = (
            "YES"
        )

        with self.assertRaises(
            ErrorDespliegue
        ):
            verificar_configuracion(entorno)

    def test_rechaza_modo_live(self):
        entorno = configuracion()

        entorno["AQUAIA_OPENAI_MODE"] = "live"

        with self.assertRaises(
            ErrorDespliegue
        ):
            verificar_configuracion(entorno)

    @patch.dict(
        os.environ,
        {"AQUAIA_ENABLE_REAL_TEST": "NO"}
    )
    def test_healthz_sin_credenciales(self):
        app = crear_aplicacion_publica(
            configuracion(),
            motor_factory=MotorFalso
        )

        resultado = solicitar(
            app,
            ruta="/healthz"
        )

        self.assertEqual(
            resultado["estado"], "200 OK"
        )

        self.assertEqual(
            resultado["contenido"], "ok"
        )

    @patch.dict(
        os.environ,
        {"AQUAIA_ENABLE_REAL_TEST": "NO"}
    )
    def test_rechaza_host_diferente(self):
        app = crear_aplicacion_publica(
            configuracion(),
            motor_factory=MotorFalso
        )

        resultado = solicitar(
            app,
            host="sitio-ajeno.example",
            autorizado=True
        )

        self.assertTrue(
            resultado["estado"].startswith("400")
        )

    @patch.dict(
        os.environ,
        {"AQUAIA_ENABLE_REAL_TEST": "NO"}
    )
    def test_web_restringida_y_cookie_segura(self):
        app = crear_aplicacion_publica(
            configuracion(),
            motor_factory=MotorFalso
        )

        sin_clave = solicitar(app)

        self.assertTrue(
            sin_clave["estado"].startswith("401")
        )

        con_clave = solicitar(
            app,
            autorizado=True
        )

        self.assertEqual(
            con_clave["estado"], "200 OK"
        )

        self.assertIn(
            "AquaIA",
            con_clave["contenido"]
        )

        cookie = con_clave["cabeceras"][
            "Set-Cookie"
        ]

        self.assertIn("Secure", cookie)
        self.assertIn("HttpOnly", cookie)

        self.assertIn(
            "Strict-Transport-Security",
            con_clave["cabeceras"]
        )


    @patch.dict(
        os.environ,
        {"AQUAIA_ENABLE_REAL_TEST": "NO"}
    )
    def test_basic_malformado_no_causa_error_500(self):
        app = crear_aplicacion_publica(
            configuracion(),
            motor_factory=MotorFalso
        )

        entorno = {
            "REQUEST_METHOD": "GET",
            "PATH_INFO": "/",
            "HTTP_HOST": "aquaia-demo.onrender.com",
            "HTTP_AUTHORIZATION": "Basic %%%",
            "REMOTE_ADDR": "127.0.0.1",
            "wsgi.input": io.BytesIO(b""),
            "CONTENT_LENGTH": "0"
        }

        resultado = {}

        def iniciar(estado, cabeceras):
            resultado["estado"] = estado

        b"".join(app(entorno, iniciar))

        self.assertTrue(
            resultado["estado"].startswith("401")
        )



if __name__ == "__main__":
    unittest.main()
