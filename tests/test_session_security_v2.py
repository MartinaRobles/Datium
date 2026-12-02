
import unittest

from modules.session_security_v2 import (
    validar_cliente_sesion,
    ErrorSeguridadSesion
)


class PruebasSeguridadSesion(unittest.TestCase):

    def test_vincular_cliente(self):

        contexto = {}

        resultado = validar_cliente_sesion(
            contexto, 3
        )

        self.assertTrue(resultado)
        self.assertEqual(
            contexto["cliente_sesion_id"],
            3
        )

    def test_mismo_cliente(self):

        contexto = {
            "cliente_sesion_id": 3
        }

        self.assertTrue(
            validar_cliente_sesion(contexto, 3)
        )

    def test_bloquear_otro_cliente(self):

        contexto = {
            "cliente_sesion_id": 3
        }

        with self.assertRaises(
            ErrorSeguridadSesion
        ):
            validar_cliente_sesion(
                contexto, 8
            )

        self.assertEqual(
            contexto["cliente_sesion_id"],
            3
        )

    def test_no_reasignar_borrador(self):

        borrador = {
            "token": "token-ficticio",
            "estado": "confirmado_sin_guardar"
        }

        contexto = {
            "cliente_sesion_id": 3,
            "borrador_interfaz": borrador
        }

        with self.assertRaises(
            ErrorSeguridadSesion
        ):
            validar_cliente_sesion(
                contexto, 8
            )

        self.assertIs(
            contexto["borrador_interfaz"],
            borrador
        )

    def test_no_asignar_datos_antiguos(self):

        contexto = {
            "borrador_interfaz": {
                "token": "token-ficticio"
            }
        }

        with self.assertRaises(
            ErrorSeguridadSesion
        ):
            validar_cliente_sesion(
                contexto, 3
            )

        self.assertNotIn(
            "cliente_sesion_id",
            contexto
        )

    def test_rechazar_cliente_invalido(self):

        for cliente_id in (
            None, 0, -1, True, "3"
        ):
            with self.subTest(cliente_id=cliente_id):
                with self.assertRaises(
                    ErrorSeguridadSesion
                ):
                    validar_cliente_sesion(
                        {}, cliente_id
                    )


if __name__ == "__main__":
    unittest.main()
