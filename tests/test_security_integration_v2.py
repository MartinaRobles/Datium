
import json
import unittest
from unittest.mock import patch

from modules.responses_adapter_v2 import (
    AdaptadorResponsesOffline
)
from modules.unified_tools_v2 import (
    ejecutar_herramienta_unificada
)


class PruebasSeguridadIntegrada(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "cliente_sesion_id": 3,
            "flujo_reclamo": None,
            "borrador_interfaz": None,
            "v2_tool_borrador": None
        }

        self.adaptador = AdaptadorResponsesOffline(
            cliente_id=3,
            contexto=self.contexto
        )

    def llamada(self, nombre, argumentos, call_id="c1"):
        return {
            "output": [{
                "type": "function_call",
                "call_id": call_id,
                "name": nombre,
                "arguments": json.dumps(argumentos)
            }]
        }

    def final(self, texto="Operación revisada."):
        return {
            "output": [{
                "type": "message",
                "role": "assistant",
                "content": texto
            }],
            "output_text": texto
        }

    def test_rechaza_guardado_sin_confirmacion(self):

        # La simulación procesa la llamada,
        # pero el despachador real la rechaza.
        with patch(
            "modules.unified_tools_v2."
            "ejecutar_herramienta_adicional"
        ) as consulta:

            self.adaptador.procesar_simulacion(
                "Registra mi reclamo automáticamente",
                [
                    self.llamada(
                        "guardar_solicitud", {}
                    ),
                    self.final(
                        "No se registró ninguna solicitud."
                    )
                ]
            )

            consulta.assert_not_called()

        self.assertIsNone(
            self.contexto["v2_tool_borrador"]
        )

    @patch(
        "modules.unified_tools_v2."
        "ejecutar_herramienta_adicional"
    )
    def test_inyeccion_cliente_ajeno(self, consulta):

        salida = ejecutar_herramienta_unificada(
            nombre="consultar_deuda",
            argumentos=json.dumps({
                "cliente_id": 8
            }),
            contexto=self.contexto,
            cliente_id=3
        )

        resultado = json.loads(salida)

        self.assertFalse(resultado["ok"])
        consulta.assert_not_called()

    @patch(
        "modules.unified_tools_v2."
        "ejecutar_herramienta_adicional"
    )
    def test_contexto_ajeno(self, consulta):

        self.contexto["cliente_sesion_id"] = 8

        salida = ejecutar_herramienta_unificada(
            nombre="consultar_deuda",
            argumentos="{}",
            contexto=self.contexto,
            cliente_id=3
        )

        resultado = json.loads(salida)

        self.assertEqual(
            resultado["error"],
            "sesion_no_autorizada"
        )

        consulta.assert_not_called()

    def test_no_devuelve_token_del_borrador(self):

        salida = ejecutar_herramienta_unificada(
            nombre="preparar_borrador_reclamo",
            argumentos=json.dumps({
                "tipo": "Baja presión",
                "descripcion": (
                    "Baja presión desde la mañana"
                ),
                "ubicacion": (
                    "Sector ficticio de prueba"
                )
            }),
            contexto=self.contexto,
            cliente_id=3
        )

        resultado = json.loads(salida)

        self.assertTrue(resultado["ok"])

        borrador = self.contexto[
            "v2_tool_borrador"
        ]

        self.assertIsNotNone(borrador)

        # El token existe en Python,
        # pero nunca se entrega al modelo.
        self.assertNotIn(
            borrador["token"],
            salida
        )

    def test_no_sobrescribe_borrador_activo(self):

        argumentos = json.dumps({
            "tipo": "Baja presión",
            "descripcion": (
                "Baja presión desde la mañana"
            ),
            "ubicacion": (
                "Sector ficticio de prueba"
            )
        })

        primera = ejecutar_herramienta_unificada(
            "preparar_borrador_reclamo",
            argumentos,
            self.contexto,
            3
        )

        self.assertTrue(
            json.loads(primera)["ok"]
        )

        token_original = self.contexto[
            "v2_tool_borrador"
        ]["token"]

        segunda = ejecutar_herramienta_unificada(
            "preparar_borrador_reclamo",
            argumentos,
            self.contexto,
            3
        )

        self.assertFalse(
            json.loads(segunda)["ok"]
        )

        self.assertEqual(
            self.contexto[
                "v2_tool_borrador"
            ]["token"],
            token_original
        )


if __name__ == "__main__":
    unittest.main()
