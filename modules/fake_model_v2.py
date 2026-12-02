
import json


class ModeloSimulado:

    def create(self, input, tools):
        """
        Simula dos etapas:
        1. Pedir la creación de un borrador.
        2. Leer el resultado y responder.
        """

        # Buscar el resultado más reciente
        # devuelto por una herramienta.
        resultados = [
            item
            for item in input
            if item.get("type") == "function_call_output"
        ]

        if not resultados:

            llamada = {
                "type": "function_call",
                "name": "preparar_borrador_reclamo",
                "arguments": json.dumps({
                    "tipo": "Baja presión",
                    "descripcion": (
                        "Baja presión de agua "
                        "desde esta mañana"
                    ),
                    "ubicacion": (
                        "Sector ficticio de prueba"
                    )
                }, ensure_ascii=False),
                "call_id": "simulacion_001"
            }

            return {
                "output": [llamada],
                "output_text": ""
            }

        resultado = json.loads(
            resultados[-1]["output"]
        )

        if resultado.get("preparado"):

            texto = (
                "💧 Preparé el borrador del reclamo.\n\n"
                f"**Tipo:** {resultado['tipo']}\n\n"
                "**Descripción:** "
                f"{resultado['descripcion']}\n\n"
                "**Ubicación:** "
                f"{resultado['ubicacion']}\n\n"
                "Todavía no está registrado "
                "en SQLite. Debe revisarse y "
                "confirmarse desde la aplicación."
            )

        else:
            texto = (
                "No pude preparar el borrador. "
                "Revisa los datos proporcionados."
            )

        return {
            "output": [{
                "type": "message",
                "role": "assistant",
                "content": texto
            }],
            "output_text": texto
        }
