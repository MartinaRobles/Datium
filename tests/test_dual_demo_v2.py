
import json
import threading
import unittest

from urllib.request import Request, urlopen
from urllib.error import HTTPError

from servidor_dual_aquaia_v2 import (
    crear_servidor_dual
)


class PruebasServidorDual(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.servidor = crear_servidor_dual(
            puerto=0
        )

        cls.puerto = (
            cls.servidor.server_address[1]
        )
        cls.base = (
            f"http://127.0.0.1:{cls.puerto}"
        )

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

    def abrir(self):
        with urlopen(
            self.base + "/dual",
            timeout=5
        ) as respuesta:
            pagina = respuesta.read().decode(
                "utf-8"
            )
            cookie = respuesta.headers.get(
                "Set-Cookie"
            )
            return (
                respuesta.status,
                pagina,
                cookie.split(";")[0]
            )

    def consultar(
        self,
        cookie,
        message,
        mode="offline",
        origin=None,
        extra=None
    ):
        if origin is None:
            origin = self.base

        cuerpo = {
            "message": message,
            "mode": mode
        }

        if extra:
            cuerpo.update(extra)

        solicitud = Request(
            self.base + "/dual/chat",
            data=json.dumps(
                cuerpo
            ).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Cookie": cookie,
                "Origin": origin,
                "X-AquaIA-Dual": "1"
            },
            method="POST"
        )

        try:
            with urlopen(
                solicitud,
                timeout=5
            ) as respuesta:
                return (
                    respuesta.status,
                    json.loads(respuesta.read())
                )

        except HTTPError as error:
            with error:
                return (
                    error.code,
                    json.loads(error.read())
                )

    def test_pagina_dual(self):
        estado, pagina, cookie = self.abrir()

        self.assertEqual(estado, 200)
        self.assertIn(
            "AquaIA", pagina
        )
        self.assertIn(
            "aquaia_dual_session=",
            cookie
        )

    def test_motor_offline(self):
        _, _, cookie = self.abrir()

        estado, datos = self.consultar(
            cookie,
            "¿Cuánto debo?",
            "offline"
        )

        self.assertEqual(estado, 200)
        self.assertEqual(
            datos["mode"],
            "offline"
        )
        self.assertIn(
            "15,000",
            datos["reply"]
        )

    def test_motor_sdk_mock(self):
        _, _, cookie = self.abrir()

        estado, datos = self.consultar(
            cookie,
            "¿Cuánto debo?",
            "mock"
        )

        self.assertEqual(estado, 200)
        self.assertEqual(
            datos["mode"],
            "mock"
        )

        self.assertIn(
            "consultar_deuda",
            [
                evento["herramienta"]
                for evento in datos["events"]
            ]
        )

    def test_dos_herramientas_mock(self):
        _, _, cookie = self.abrir()

        estado, datos = self.consultar(
            cookie,
            (
                "¿Cuánto debo y cómo cambió "
                "mi consumo?"
            ),
            "mock"
        )

        self.assertEqual(estado, 200)

        nombres = {
            evento["herramienta"]
            for evento in datos["events"]
        }

        self.assertEqual(
            nombres,
            {
                "consultar_deuda",
                "consultar_comparacion_consumo"
            }
        )

    def test_no_acepta_live(self):
        _, _, cookie = self.abrir()

        estado, datos = self.consultar(
            cookie,
            "¿Cuánto debo?",
            "live"
        )

        self.assertEqual(estado, 400)
        self.assertEqual(
            datos["error"],
            "modo_no_permitido"
        )

    def test_no_permite_cliente_id(self):
        _, _, cookie = self.abrir()

        estado, datos = self.consultar(
            cookie,
            "¿Cuánto debo?",
            "mock",
            extra={"cliente_id": 8}
        )

        self.assertEqual(estado, 400)
        self.assertEqual(
            datos["error"],
            "campos_no_permitidos"
        )

    def test_rechaza_origen_ajeno(self):
        _, _, cookie = self.abrir()

        estado, datos = self.consultar(
            cookie,
            "¿Cuánto debo?",
            "offline",
            origin="http://otro.invalid"
        )

        self.assertEqual(estado, 403)

    def test_sesiones_independientes(self):
        """
        Comprueba solamente las dos sesiones
        creadas por esta prueba.

        No depende de las sesiones que hayan
        creado otras pruebas.
        """

        # Crear dos sesiones independientes.
        _, _, cookie_a = self.abrir()
        _, _, cookie_b = self.abrir()

        self.assertNotEqual(
            cookie_a,
            cookie_b
        )

        # Obtener los identificadores
        # de estas dos sesiones.
        token_a = cookie_a.split("=", 1)[1]
        token_b = cookie_b.split("=", 1)[1]

        # La sesión A utiliza SDK Mock.
        estado_a, _ = self.consultar(
            cookie_a,
            "¿Cuánto debo?",
            "mock"
        )

        # La sesión B utiliza motor offline.
        estado_b, _ = self.consultar(
            cookie_b,
            "¿Cuánto debo?",
            "offline"
        )

        self.assertEqual(estado_a, 200)
        self.assertEqual(estado_b, 200)

        # Recuperar solamente las sesiones
        # recién creadas.
        sesiones = self.servidor.sesiones_duales

        self.assertIn(token_a, sesiones)
        self.assertIn(token_b, sesiones)

        sesion_a = sesiones[token_a]
        sesion_b = sesiones[token_b]

        # Cada navegador tiene motores propios.
        self.assertIsNot(
            sesion_a.offline,
            sesion_b.offline
        )

        self.assertIsNot(
            sesion_a.mock,
            sesion_b.mock
        )

        # Ambas sesiones utilizan únicamente
        # el cliente sintético autorizado.
        self.assertEqual(
            sesion_a.offline.cliente_id,
            3
        )

        self.assertEqual(
            sesion_b.offline.cliente_id,
            3
        )

        self.assertEqual(
            sesion_a.mock.cliente_id,
            3
        )

        self.assertEqual(
            sesion_b.mock.cliente_id,
            3
        )

        # A utilizó el modo Mock.
        self.assertEqual(
            len(sesion_a.mock.historial),
            2
        )

        # B no utilizó el modo Mock.
        self.assertEqual(
            len(sesion_b.mock.historial),
            0
        )

        # A no utilizó el motor offline.
        self.assertEqual(
            sesion_a.offline.contexto.get(
                "numero_turno", 0
            ),
            0
        )

        # B sí utilizó el motor offline.
        self.assertEqual(
            sesion_b.offline.contexto.get(
                "numero_turno", 0
            ),
            1
        )



if __name__ == "__main__":
    unittest.main()
