
import json
import unittest
from unittest.mock import patch

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.session_security_v2 import (
    ErrorSeguridadSesion
)


class PruebasMotorMulticanal(unittest.TestCase):

    def setUp(self):

        self.motor = MotorMulticanalSimulado(
            cliente_id=3
        )

    @patch(
        "modules.multichannel_engine_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_consulta_facturacion(self, ejecutar):

        ejecutar.return_value = json.dumps({
            "ok": True,
            "herramienta": "consultar_deuda",
            "datos": {
                "monto_pendiente_clp": 15000
            }
        })

        respuesta = self.motor.procesar(
            "¿Cuánto debo?"
        )

        self.assertIn("15,000", respuesta)

        self.assertEqual(
            self.motor.contexto["ultimo_tema"],
            "facturacion"
        )

        ejecutar.assert_called_once()

    @patch(
        "modules.multichannel_engine_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_dos_turnos_consumo(self, ejecutar):

        ejecutar.return_value = json.dumps({
            "ok": True,
            "herramienta": (
                "consultar_comparacion_consumo"
            ),
            "datos": {
                "texto": (
                    "Total mensual: 1000 litros\n"
                    "Promedio diario: 33 litros"
                )
            }
        })

        primera = self.motor.procesar(
            "¿Cómo cambió mi consumo mensual?"
        )

        segunda = self.motor.procesar(
            "¿Y el promedio diario?"
        )

        self.assertIn(
            "Total mensual",
            primera
        )

        self.assertIn(
            "Promedio diario: 33 litros",
            segunda
        )

        self.assertNotIn(
            "Total mensual: 1000 litros",
            segunda
        )

        self.assertEqual(
            ejecutar.call_count,
            2
        )

    @patch(
        "modules.multichannel_engine_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_no_consulta_otro_cliente(self, ejecutar):

        self.motor.contexto[
            "cliente_sesion_id"
        ] = 8

        respuesta = self.motor.procesar(
            "¿Cuánto debo?"
        )

        self.assertIn(
            "No puedo verificar",
            respuesta
        )

        ejecutar.assert_not_called()

    def test_no_permite_cambiar_cliente_al_iniciar(self):

        with self.assertRaises(
            ErrorSeguridadSesion
        ):
            MotorMulticanalSimulado(
                cliente_id=8,
                contexto={
                    "cliente_sesion_id": 3
                }
            )

    @patch(
        "modules.multichannel_engine_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_no_hace_llamada_para_frase_desconocida(
        self, ejecutar
    ):

        respuesta = self.motor.procesar(
            "Necesito información no definida"
        )

        self.assertIn(
            "esta simulación",
            respuesta
        )

        ejecutar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
