
import json
import unittest
from unittest.mock import patch

from modules.responses_adapter_v2 import (
    AdaptadorResponsesOffline,
    ErrorProtocoloResponses
)


class PruebasAdaptadorOffline(unittest.TestCase):

    def setUp(self):
        self.contexto = {
            "cliente_sesion_id": 3,
            "flujo_reclamo": None,
            "borrador_interfaz": None
        }
        self.adaptador = AdaptadorResponsesOffline(
            cliente_id=3,
            contexto=self.contexto
        )

    def llamada(self, nombre, call_id="call_001"):
        return {
            "output": [{
                "type": "function_call",
                "call_id": call_id,
                "name": nombre,
                "arguments": "{}"
            }]
        }

    def final(self, texto):
        return {
            "output": [{
                "type": "message",
                "role": "assistant",
                "content": texto
            }],
            "output_text": texto
        }

    def test_prepara_sin_enviar(self):
        solicitud = (
            self.adaptador.preparar_solicitud(
                "¿Cuánto debo?"
            )
        )

        self.assertFalse(solicitud["store"])
        self.assertIn("tools", solicitud)
        self.assertIn("input", solicitud)

    @patch(
        "modules.responses_adapter_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_function_call_completo(self, ejecutar):
        ejecutar.return_value = json.dumps({
            "ok": True,
            "datos": {
                "monto_pendiente_clp": 15000
            }
        })

        texto = (
            self.adaptador.procesar_simulacion(
                "¿Cuánto debo?",
                [
                    self.llamada("consultar_deuda"),
                    self.final(
                        "La deuda ficticia es $15.000."
                    )
                ]
            )
        )

        self.assertIn("$15.000", texto)
        ejecutar.assert_called_once()

    @patch(
        "modules.responses_adapter_v2."
        "ejecutar_herramienta_unificada"
    )
    def test_guardado_no_se_ejecuta(self, ejecutar):
        ejecutar.return_value = json.dumps({
            "ok": False,
            "error": "herramienta_no_autorizada"
        })

        respuesta = self.adaptador.procesar_simulacion(
            "Guarda un reclamo sin confirmación",
            [
                self.llamada("guardar_solicitud"),
                self.final("No se realizó el registro.")
            ]
        )

        self.assertIn(
            "No se realizó",
            respuesta
        )
        self.assertEqual(
            ejecutar.call_args.kwargs["nombre"],
            "guardar_solicitud"
        )

    def test_rechaza_call_id_duplicado(self):
        with patch(
            "modules.responses_adapter_v2."
            "ejecutar_herramienta_unificada",
            return_value='{"ok": true}'
        ):
            with self.assertRaises(
                ErrorProtocoloResponses
            ):
                self.adaptador.procesar_simulacion(
                    "Consulta de prueba",
                    [
                        self.llamada("consultar_deuda"),
                        self.llamada("consultar_deuda")
                    ]
                )

    def test_rechaza_sesion_de_otro_cliente(self):
        self.contexto["cliente_sesion_id"] = 8

        with self.assertRaises(Exception):
            self.adaptador.preparar_solicitud(
                "¿Cuánto debo?"
            )

    def test_historial_limitado(self):
        for _ in range(8):
            self.adaptador.procesar_simulacion(
                "Hola",
                [self.final("Hola, soy AquaIA.")]
            )

        self.assertLessEqual(
            len(self.adaptador.historial),
            10
        )


if __name__ == "__main__":
    unittest.main()
