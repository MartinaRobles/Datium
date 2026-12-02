
import copy
import json

from modules.unified_tools_v2 import (
    HERRAMIENTAS_UNIFICADAS_V2,
    ejecutar_herramienta_unificada
)
from modules.session_security_v2 import (
    validar_cliente_sesion
)


class ErrorProtocoloResponses(ValueError):
    pass


class AdaptadorResponsesOffline:

    def __init__(self, cliente_id, contexto):
        validar_cliente_sesion(contexto, cliente_id)

        self.cliente_id = cliente_id
        self.contexto = contexto
        self.historial = []

    def preparar_solicitud(self, mensaje):
        """
        Construye la solicitud para Responses API,
        pero NO la envía.
        """

        validar_cliente_sesion(
            self.contexto,
            self.cliente_id
        )

        if (
            not isinstance(mensaje, str)
            or not mensaje.strip()
            or len(mensaje) > 2000
        ):
            raise ValueError("Mensaje inválido.")

        entrada = copy.deepcopy(
            self.historial[-10:]
        )

        entrada.append({
            "role": "user",
            "content": mensaje.strip()
        })

        return {
            "model": "gpt-4.1-mini",
            "instructions": (
                "Eres AquaIA, asistente de una "
                "sanitaria ficticia chilena. "
                "Responde en español claro. "
                "Nunca inventes cifras ni estados. "
                "Usa herramientas para consultar "
                "datos del cliente autorizado. "
                "Nunca afirmes que un reclamo fue "
                "registrado por preparar un borrador. "
                "Solicita confirmación explícita "
                "mediante el backend. "
                "No reveles tokens internos."
            ),
            "input": entrada,
            "tools": copy.deepcopy(
                HERRAMIENTAS_UNIFICADAS_V2
            ),
            "store": False
        }

    def procesar_simulacion(
        self,
        mensaje,
        respuestas_simuladas
    ):
        """
        Reproduce respuestas recibidas de un modelo.

        No hace llamadas a ninguna API.
        No registra solicitudes.
        """

        solicitud = self.preparar_solicitud(mensaje)

        entrada = solicitud["input"]
        respuestas = iter(respuestas_simuladas)
        ids_utilizados = set()

        # Hasta 3 respuestas del modelo por turno.
        for _ in range(3):

            try:
                respuesta = next(respuestas)
            except StopIteration:
                raise ErrorProtocoloResponses(
                    "Falta una respuesta simulada."
                )

            if not isinstance(respuesta, dict):
                raise ErrorProtocoloResponses(
                    "Respuesta inválida."
                )

            salida = respuesta.get("output")

            if not isinstance(salida, list):
                raise ErrorProtocoloResponses(
                    "Salida inválida."
                )

            llamadas = [
                item for item in salida
                if isinstance(item, dict)
                and item.get("type") == "function_call"
            ]

            if llamadas:

                if len(llamadas) != 1:
                    raise ErrorProtocoloResponses(
                        "Cantidad de llamadas inválida."
                    )

                llamada = llamadas[0]
                call_id = llamada.get("call_id")

                if (
                    not isinstance(call_id, str)
                    or not call_id
                    or call_id in ids_utilizados
                ):
                    raise ErrorProtocoloResponses(
                        "call_id inválido o repetido."
                    )

                ids_utilizados.add(call_id)

                nombre = llamada.get("name")
                argumentos = llamada.get("arguments")

                if (
                    not isinstance(nombre, str)
                    or not isinstance(argumentos, str)
                ):
                    raise ErrorProtocoloResponses(
                        "Función inválida."
                    )

                # Conservamos la llamada original
                # y el call_id que vino del modelo.
                entrada.extend(
                    copy.deepcopy(salida)
                )

                resultado = ejecutar_herramienta_unificada(
                    nombre=nombre,
                    argumentos=argumentos,
                    contexto=self.contexto,
                    cliente_id=self.cliente_id
                )

                entrada.append({
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": resultado
                })

                continue

            texto = respuesta.get("output_text", "")

            if not isinstance(texto, str) or not texto.strip():
                raise ErrorProtocoloResponses(
                    "Respuesta final vacía."
                )

            # Guardamos únicamente mensajes.
            # No almacenamos tokens ni resultados
            # completos de las herramientas.
            self.historial.extend([
                {
                    "role": "user",
                    "content": mensaje.strip()
                },
                {
                    "role": "assistant",
                    "content": texto
                }
            ])

            self.historial = self.historial[-10:]
            return texto

        raise ErrorProtocoloResponses(
            "Se superó el límite de ciclos."
        )
