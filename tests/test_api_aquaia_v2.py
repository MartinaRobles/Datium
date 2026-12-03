
import json
import threading
import unittest

from urllib.request import (
    Request,
    urlopen
)
from urllib.error import HTTPError

from api_aquaia_v2 import crear_servidor


class PruebasAPIAquaIA(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Puerto 0 = el sistema elige
        # un puerto local disponible.
        cls.servidor = crear_servidor(puerto=0)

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

    def setUp(self):
        # Credenciales de prueba creadas
        # directamente por el servidor.
        self.tokens = {
            sesion.motor.cliente_id: token
            for token, sesion in (
                self.servidor.sesiones.items()
            )
        }

    def solicitar(
        self,
        mensaje=None,
        cliente=3,
        token=None,
        cuerpo=None,
        ruta="/v1/chat"
    ):
        if cuerpo is None:
            cuerpo = {"message": mensaje}

        if token is None:
            token = self.tokens[cliente]

        solicitud = Request(
            self.base + ruta,
            data=json.dumps(
                cuerpo
            ).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": (
                    "Bearer " + token
                )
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
            return (
                error.code,
                json.loads(error.read())
            )

    def test_health(self):
        with urlopen(
            self.base + "/health",
            timeout=5
        ) as respuesta:

            datos = json.loads(
                respuesta.read()
            )

        self.assertEqual(
            datos["mode"],
            "synthetic_offline"
        )

    def test_consulta_deuda_cliente_03(self):
        estado, datos = self.solicitar(
            "¿Cuánto debo?",
            cliente=3
        )

        self.assertEqual(estado, 200)
        self.assertIn(
            "15,000",
            datos["reply"]
        )

    def test_aislamiento_cliente_08(self):
        estado, datos = self.solicitar(
            "¿Cuánto debo?",
            cliente=8
        )

        self.assertEqual(estado, 200)
        self.assertIn(
            "28,000",
            datos["reply"]
        )
        self.assertNotIn(
            "15,000",
            datos["reply"]
        )

    def test_token_invalido(self):
        estado, datos = self.solicitar(
            "¿Cuánto debo?",
            token="token_falso"
        )

        self.assertEqual(estado, 401)
        self.assertEqual(
            datos["error"],
            "no_autorizado"
        )

    def test_no_permite_cliente_id(self):
        estado, datos = self.solicitar(
            cuerpo={
                "message": "¿Cuánto debo?",
                "cliente_id": 8
            }
        )

        self.assertEqual(estado, 400)
        self.assertEqual(
            datos["error"],
            "campos_no_permitidos"
        )

    def test_memoria_entre_turnos(self):
        self.solicitar(
            "¿Cómo cambió mi consumo mensual?"
        )

        estado, datos = self.solicitar(
            "¿Y el promedio diario?"
        )

        self.assertEqual(estado, 200)
        self.assertIn(
            "Promedio diario",
            datos["reply"]
        )
        self.assertNotIn(
            "Consumo total mensual",
            datos["reply"]
        )

    def test_eventos_no_exponen_token(self):
        estado, datos = self.solicitar(
            "¿Cuánto debo?"
        )

        self.assertEqual(estado, 200)

        contenido = json.dumps(datos)

        for token in self.tokens.values():
            self.assertNotIn(
                token,
                contenido
            )

        self.assertEqual(
            set(datos),
            {"reply", "events"}
        )

    def test_rechaza_mensaje_largo(self):
        estado, datos = self.solicitar(
            "a" * 2001
        )

        self.assertEqual(estado, 400)
        self.assertEqual(
            datos["error"],
            "mensaje_invalido"
        )


if __name__ == "__main__":
    unittest.main()
