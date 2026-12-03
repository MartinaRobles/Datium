
import json
import threading
import unittest

from http.cookies import SimpleCookie
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from api_aquaia_v2 import crear_servidor


class PruebasWebDemo(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.servidor = crear_servidor(puerto=0)
        cls.puerto = cls.servidor.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.puerto}"

        cls.hilo = threading.Thread(
            target=cls.servidor.serve_forever,
            daemon=True
        )
        cls.hilo.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()
        cls.hilo.join(timeout=5)

    def abrir_web(self):
        with urlopen(
            self.base + "/",
            timeout=5
        ) as respuesta:
            pagina = respuesta.read().decode("utf-8")
            cookie = respuesta.headers.get("Set-Cookie")
            return respuesta.status, pagina, cookie

    def enviar(self, cookie, cuerpo, origen=None):
        if origen is None:
            origen = self.base

        solicitud = Request(
            self.base + "/web/chat",
            data=json.dumps(cuerpo).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Cookie": cookie,
                "Origin": origen,
                "X-AquaIA-Web": "1"
            },
            method="POST"
        )

        try:
            with urlopen(solicitud, timeout=5) as r:
                return r.status, json.loads(r.read())
        except HTTPError as error:
            with error:
                return error.code, json.loads(error.read())

    def test_pagina_principal(self):
        estado, pagina, cookie = self.abrir_web()

        self.assertEqual(estado, 200)
        self.assertIn("AquaIA", pagina)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)

    def test_chat_funciona(self):
        _, _, cookie = self.abrir_web()

        estado, datos = self.enviar(
            cookie,
            {"message": "¿Cuánto debo?"}
        )

        self.assertEqual(estado, 200)
        self.assertIn("15,000", datos["reply"])

    def test_memoria_dos_turnos(self):
        _, _, cookie = self.abrir_web()

        self.enviar(
            cookie,
            {
                "message": (
                    "¿Cómo cambió mi consumo mensual?"
                )
            }
        )

        estado, datos = self.enviar(
            cookie,
            {"message": "¿Y el promedio diario?"}
        )

        self.assertEqual(estado, 200)
        self.assertIn("110.00", datos["reply"])
        self.assertNotIn(
            "Consumo total mensual",
            datos["reply"]
        )

    def test_bloquea_cliente_ajeno(self):
        _, _, cookie = self.abrir_web()

        estado, datos = self.enviar(
            cookie,
            {
                "message": "¿Cuánto debo?",
                "cliente_id": 8
            }
        )

        self.assertEqual(estado, 400)
        self.assertEqual(
            datos["error"],
            "campos_no_permitidos"
        )

    def test_rechaza_sin_cookie(self):
        estado, _ = self.enviar(
            "",
            {"message": "¿Cuánto debo?"}
        )

        self.assertEqual(estado, 401)

    def test_rechaza_origen_ajeno(self):
        _, _, cookie = self.abrir_web()

        estado, _ = self.enviar(
            cookie,
            {"message": "¿Cuánto debo?"},
            origen="http://sitio-ajeno.invalid"
        )

        self.assertEqual(estado, 403)

    
    def test_sesiones_independientes(self):
        _, _, cookie_a = self.abrir_web()
        _, _, cookie_b = self.abrir_web()

        # Extraemos las credenciales generadas
        # exclusivamente para esta prueba.
        cookies_a = SimpleCookie()
        cookies_a.load(cookie_a)

        cookies_b = SimpleCookie()
        cookies_b.load(cookie_b)

        token_a = cookies_a[
            "aquaia_demo_session"
        ].value

        token_b = cookies_b[
            "aquaia_demo_session"
        ].value

        self.assertNotEqual(token_a, token_b)

        estado_a, _ = self.enviar(
            cookie_a,
            {
                "message": (
                    "¿Cómo cambió mi consumo mensual?"
                )
            }
        )

        estado_b, _ = self.enviar(
            cookie_b,
            {"message": "¿Cuánto debo?"}
        )

        self.assertEqual(estado_a, 200)
        self.assertEqual(estado_b, 200)

        # Consultamos solo las dos sesiones
        # creadas por esta prueba.
        sesiones = self.servidor.web_sessions

        sesion_a = sesiones[token_a]
        sesion_b = sesiones[token_b]

        self.assertIsNot(
            sesion_a.motor,
            sesion_b.motor
        )

        self.assertEqual(
            sesion_a.motor.contexto["ultimo_tema"],
            "consumo"
        )

        self.assertEqual(
            sesion_b.motor.contexto["ultimo_tema"],
            "facturacion"
        )

        self.assertEqual(
            sesion_a.motor.contexto["numero_turno"],
            1
        )

        self.assertEqual(
            sesion_b.motor.contexto["numero_turno"],
            1
        )


    def test_no_expone_tokens_bearer(self):
        _, pagina, _ = self.abrir_web()

        for token in self.servidor.sesiones:
            self.assertNotIn(token, pagina)

    def test_javascript_se_sirve(self):
        with urlopen(
            self.base + "/demo.js",
            timeout=5
        ) as respuesta:
            javascript = respuesta.read().decode("utf-8")

        self.assertIn("textContent", javascript)
        self.assertNotIn("innerHTML", javascript)


if __name__ == "__main__":
    unittest.main()
