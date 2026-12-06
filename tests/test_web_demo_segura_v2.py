
import base64
import io
import json
import os
import unittest
from unittest.mock import patch

from web_demo_segura_v2 import (
    WebAquaIASegura,
    ConfiguracionInsegura
)


CLAVE = "ClaveFicticiaMuyLarga2026!"
ORIGEN = "http://127.0.0.1:8790"


class MotorFalso:
    def __init__(self):
        self.contador = 0

    def procesar(self, mensaje):
        self.contador += 1
        return (
            f"Mensaje {self.contador}: {mensaje}"
        )


def solicitar(
    app,
    ruta="/",
    metodo="GET",
    datos=None,
    clave=CLAVE,
    cookie="",
    origen=ORIGEN,
    ip="127.0.0.1"
):
    autorizacion = base64.b64encode(
        f"demo:{clave}".encode()
    ).decode()

    cuerpo = (
        json.dumps(datos).encode()
        if datos is not None
        else b""
    )

    entorno = {
        "REQUEST_METHOD": metodo,
        "PATH_INFO": ruta,
        "REMOTE_ADDR": ip,
        "HTTP_AUTHORIZATION": (
            "Basic " + autorizacion
        ),
        "HTTP_COOKIE": cookie,
        "HTTP_ORIGIN": origen,
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": str(len(cuerpo)),
        "wsgi.input": io.BytesIO(cuerpo)
    }

    metadatos = {}

    def iniciar(estado, cabeceras):
        metadatos["estado"] = estado
        metadatos["cabeceras"] = dict(
            cabeceras
        )

    contenido = b"".join(
        app(entorno, iniciar)
    )

    metadatos["contenido"] = contenido.decode(
        "utf-8"
    )

    return metadatos


def aplicacion():
    return WebAquaIASegura(
        password=CLAVE,
        origen=ORIGEN,
        motor_factory=MotorFalso
    )


def cookie_de(respuesta):
    valor = respuesta["cabeceras"][
        "Set-Cookie"
    ]
    return valor.split(";", 1)[0]


class PruebasWebSegura(unittest.TestCase):

    def test_rechaza_sin_clave_correcta(self):
        app = aplicacion()

        resultado = solicitar(
            app, clave="incorrecta"
        )

        self.assertTrue(
            resultado["estado"].startswith("401")
        )

    def test_acepta_clave_correcta(self):
        resultado = solicitar(aplicacion())

        self.assertTrue(
            resultado["estado"].startswith("200")
        )

        self.assertIn(
            "AquaIA",
            resultado["contenido"]
        )

    def test_requiere_password_fuerte(self):
        with self.assertRaises(
            ConfiguracionInsegura
        ):
            WebAquaIASegura(
                password="1234",
                origen=ORIGEN,
                motor_factory=MotorFalso
            )

    def test_produccion_requiere_https(self):
        with self.assertRaises(
            ConfiguracionInsegura
        ):
            WebAquaIASegura(
                password=CLAVE,
                origen=ORIGEN,
                produccion=True,
                motor_factory=MotorFalso
            )

    def test_cookie_segura_en_produccion(self):
        app = WebAquaIASegura(
            password=CLAVE,
            origen="https://aquaia.example.com",
            produccion=True,
            motor_factory=MotorFalso
        )

        respuesta = solicitar(app)

        cookie = respuesta["cabeceras"][
            "Set-Cookie"
        ]

        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertIn("Secure", cookie)

    def test_rechaza_origen_ajeno(self):
        app = aplicacion()
        inicio = solicitar(app)
        cookie = cookie_de(inicio)

        resultado = solicitar(
            app,
            ruta="/api/chat",
            metodo="POST",
            datos={"mensaje": "Hola"},
            cookie=cookie,
            origen="https://sitio-ajeno.example"
        )

        self.assertTrue(
            resultado["estado"].startswith("403")
        )

    def test_sesiones_independientes(self):
        app = aplicacion()

        sesion_a = cookie_de(solicitar(app))
        sesion_b = cookie_de(solicitar(app))

        primera = solicitar(
            app, "/api/chat", "POST",
            {"mensaje": "Hola"},
            cookie=sesion_a
        )

        segunda = solicitar(
            app, "/api/chat", "POST",
            {"mensaje": "Hola"},
            cookie=sesion_b
        )

        texto_a = json.loads(
            primera["contenido"]
        )["respuesta"]

        texto_b = json.loads(
            segunda["contenido"]
        )["respuesta"]

        self.assertIn("Mensaje 1", texto_a)
        self.assertIn("Mensaje 1", texto_b)

    def test_no_crea_sesion_con_cookie_falsa(self):
        app = aplicacion()

        resultado = solicitar(
            app, "/api/chat", "POST",
            {"mensaje": "Hola"},
            cookie="aquaia_demo=sesion_inventada"
        )

        self.assertTrue(
            resultado["estado"].startswith("403")
        )


if __name__ == "__main__":
    unittest.main()
