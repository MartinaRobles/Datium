
import json

from modules.ai_complaint_tools_v2 import (
    HERRAMIENTAS_RECLAMOS,
    ejecutar_herramienta_reclamo
)


class CoordinadorHerramientas:

    def __init__(self, modelo):
        """
        modelo debe tener un método create()
        que reciba input y tools.
        """
        self.modelo = modelo
        self.historial = []
        self.contexto = {
            "v2_tool_borrador": None
        }

    def procesar(self, mensaje):

        if not isinstance(mensaje, str):
            return "No recibí un mensaje válido."

        mensaje = mensaje.strip()

        if not mensaje:
            return "¿Qué necesitas consultar? 💧"

        if len(mensaje) > 2000:
            return "¿Puedes resumir tu mensaje?"

        # Evitamos guardar turnos incompletos.
        entrada = list(self.historial)

        entrada.append({
            "role": "user",
            "content": mensaje
        })

        for _ in range(3):

            respuesta = self.modelo.create(
                input=entrada,
                tools=HERRAMIENTAS_RECLAMOS
            )

            salida = respuesta["output"]

            # Conservar solicitudes de funciones
            # en el historial del turno.
            entrada.extend(salida)

            llamadas = [
                item for item in salida
                if item.get("type") == "function_call"
            ]

            if not llamadas:

                texto = respuesta.get(
                    "output_text", ""
                ).strip()

                if not texto:
                    return (
                        "No pude preparar una respuesta."
                    )

                self.historial = entrada
                return texto

            for llamada in llamadas:

                nombre = llamada.get("name", "")
                argumentos = llamada.get(
                    "arguments", "{}"
                )
                call_id = llamada.get("call_id")

                if not isinstance(call_id, str) or not call_id:
                    return (
                        "La solicitud de herramienta "
                        "no tiene un identificador válido."
                    )

                resultado = ejecutar_herramienta_reclamo(
                    nombre=nombre,
                    argumentos=argumentos,
                    contexto=self.contexto
                )

                entrada.append({
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": resultado
                })

        return (
            "No pude completar el proceso "
            "de herramientas. Intenta nuevamente."
        )
