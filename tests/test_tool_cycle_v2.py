
import unittest

from modules.fake_model_v2 import ModeloSimulado
from modules.tool_cycle_v2 import (
    CoordinadorHerramientas
)


class ModeloProhibido:

    def create(self, input, tools):

        resultados = [
            x for x in input
            if x.get("type") == "function_call_output"
        ]

        if resultados:
            return {
                "output": [{
                    "type": "message",
                    "role": "assistant",
                    "content": "Operación rechazada"
                }],
                "output_text": "Operación rechazada"
            }

        return {
            "output": [{
                "type": "function_call",
                "name": "guardar_solicitud",
                "arguments": "{}",
                "call_id": "prohibida_001"
            }],
            "output_text": ""
        }


class PruebasCiclo(unittest.TestCase):

    def test_prepara_sin_guardar(self):

        coordinador = CoordinadorHerramientas(
            ModeloSimulado()
        )

        texto = coordinador.procesar(
            "Quiero registrar un reclamo"
        )

        self.assertIn("borrador", texto)

        borrador = coordinador.contexto[
            "v2_tool_borrador"
        ]

        self.assertEqual(
            borrador["estado"],
            "pendiente_confirmacion"
        )

    def test_identificador_de_llamada(self):

        coordinador = CoordinadorHerramientas(
            ModeloSimulado()
        )

        coordinador.procesar(
            "Quiero registrar un reclamo"
        )

        llamadas = [
            item for item in coordinador.historial
            if item.get("type") == "function_call"
        ]

        resultados = [
            item for item in coordinador.historial
            if item.get("type") == "function_call_output"
        ]

        self.assertEqual(
            llamadas[0]["call_id"],
            resultados[0]["call_id"]
        )

    def test_no_ejecuta_guardado_prohibido(self):

        coordinador = CoordinadorHerramientas(
            ModeloProhibido()
        )

        coordinador.procesar(
            "Registra una solicitud sin confirmar"
        )

        self.assertIsNone(
            coordinador.contexto["v2_tool_borrador"]
        )

        resultados = [
            item for item in coordinador.historial
            if item.get("type") == "function_call_output"
        ]

        self.assertIn(
            "Herramienta no autorizada",
            resultados[0]["output"]
        )

    def test_no_sobrescribe_borrador(self):

        coordinador = CoordinadorHerramientas(
            ModeloSimulado()
        )

        coordinador.procesar("Primer reclamo")

        token_original = coordinador.contexto[
            "v2_tool_borrador"
        ]["token"]

        coordinador.procesar("Segundo reclamo")

        self.assertEqual(
            token_original,
            coordinador.contexto[
                "v2_tool_borrador"
            ]["token"]
        )


if __name__ == "__main__":
    unittest.main()
