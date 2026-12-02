
import unittest
from unittest.mock import patch

from modules.operation_recovery_v2 import (
    recuperar_estado_operacion
)


TOKEN = "7f99eaa0-e220-4a56-9249-e3edacf98a01"


class PruebasRecuperacion(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "cliente_sesion_id": 3
        }

        self.borrador = {
            "token": TOKEN,
            "estado": "confirmado_sin_guardar"
        }

    @patch(
        "modules.operation_recovery_v2."
        "consultar_operacion"
    )
    def test_registro_confirmado(self, consultar):

        consultar.return_value = {
            "solicitud_id": 25,
            "registrada": True
        }

        resultado = recuperar_estado_operacion(
            3, self.contexto, self.borrador
        )

        self.assertEqual(
            resultado["estado"],
            "registrada"
        )

        self.assertEqual(
            resultado["solicitud_id"],
            25
        )

        consultar.assert_called_once_with(
            3, TOKEN
        )

    @patch(
        "modules.operation_recovery_v2."
        "consultar_operacion"
    )
    def test_operacion_no_encontrada(self, consultar):

        consultar.return_value = None

        resultado = recuperar_estado_operacion(
            3, self.contexto, self.borrador
        )

        self.assertEqual(
            resultado["estado"],
            "no_encontrada"
        )

    @patch(
        "modules.operation_recovery_v2."
        "consultar_operacion"
    )
    def test_sqlite_no_disponible(self, consultar):

        consultar.side_effect = RuntimeError(
            "Falla simulada"
        )

        resultado = recuperar_estado_operacion(
            3, self.contexto, self.borrador
        )

        self.assertEqual(
            resultado["estado"],
            "no_verificable"
        )

        self.assertEqual(
            self.borrador["token"],
            TOKEN
        )

    @patch(
        "modules.operation_recovery_v2."
        "consultar_operacion"
    )
    def test_otro_cliente_bloqueado(self, consultar):

        resultado = recuperar_estado_operacion(
            8, self.contexto, self.borrador
        )

        self.assertEqual(
            resultado["estado"],
            "no_verificable"
        )

        consultar.assert_not_called()

    @patch(
        "modules.operation_recovery_v2."
        "consultar_operacion"
    )
    def test_token_invalido(self, consultar):

        self.borrador["token"] = "invalido"

        resultado = recuperar_estado_operacion(
            3, self.contexto, self.borrador
        )

        self.assertEqual(
            resultado["estado"],
            "no_verificable"
        )

        consultar.assert_not_called()

    @patch(
        "modules.operation_recovery_v2."
        "consultar_operacion"
    )
    def test_no_verificar_sin_confirmacion(
        self, consultar
    ):

        self.borrador["estado"] = (
            "pendiente_confirmacion"
        )

        resultado = recuperar_estado_operacion(
            3, self.contexto, self.borrador
        )

        self.assertEqual(
            resultado["estado"],
            "no_verificable"
        )

        consultar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
