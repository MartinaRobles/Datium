
import copy
import json
from unittest.mock import Mock

from modules.openai_gateway_v2 import (
    OpenAIGatewayV2
)
from modules.responses_adapter_v2 import (
    AdaptadorResponsesOffline
)
from modules.unified_tools_v2 import (
    ejecutar_herramienta_unificada
)
from modules.session_security_v2 import (
    validar_cliente_sesion
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)

from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)


class ErrorPuenteSDK(ValueError):
    pass


def convertir_elemento(elemento):
    """
    Admite diccionarios y objetos similares
    a los devueltos por el SDK de Python.
    """
    if isinstance(elemento, dict):
        return copy.deepcopy(elemento)

    if callable(getattr(elemento, "model_dump", None)):
        datos = elemento.model_dump(
            exclude_none=True
        )

        if isinstance(datos, dict):
            return datos

    raise ErrorPuenteSDK(
        "Elemento de respuesta no compatible."
    )


class PuenteSDKMockV2:

    def __init__(
        self,
        cliente_id,
        contexto,
        cliente_mock
    ):
        validar_cliente_sesion(
            contexto,
            cliente_id
        )

        # Rechazar objetos del SDK real.
        # Este puente SOLO admite mocks.
        if not isinstance(cliente_mock, Mock):
            raise ErrorPuenteSDK(
                "Solo se permiten clientes Mock."
            )

        self.cliente_id = cliente_id
        self.contexto = contexto

        self.gateway = OpenAIGatewayV2(
            modo="mock",
            cliente_mock=cliente_mock
        )

        self.preparador = AdaptadorResponsesOffline(
            cliente_id=cliente_id,
            contexto=contexto
        )

        self.historial = []
        self.eventos = []

    def procesar(self, mensaje):

        validar_cliente_sesion(
            self.contexto,
            self.cliente_id
        )

        if (
            not isinstance(mensaje, str)
            or not mensaje.strip()
            or len(mensaje) > 2000
        ):
            raise ErrorPuenteSDK(
                "Mensaje inválido."
            )

        solicitud = (
            self.preparador.preparar_solicitud(
                mensaje
            )
        )

        solicitud["input"] = (
            copy.deepcopy(self.historial[-10:])
            + [{
                "role": "user",
                "content": mensaje.strip()
            }]
        )

        # Resultados limitados, sin datos
        # privados ni argumentos del modelo.
        self.eventos = []

        # Límite de respuestas del modelo
        # durante un mismo turno.
        ids = set()

        for _ in range(4):

            # Esta llamada va a Mock.responses.create.
            # NO utiliza OpenAI real.
            respuesta = self.gateway.crear_respuesta(
                solicitud
            )

            salida = getattr(
                respuesta,
                "output",
                None
            )

            if not isinstance(salida, list):
                raise ErrorPuenteSDK(
                    "Respuesta SDK inválida."
                )

            elementos = [
                convertir_elemento(item)
                for item in salida
            ]

            llamadas = [
                item
                for item in elementos
                if item.get("type") == "function_call"
            ]

            if not llamadas:

                texto = getattr(
                    respuesta,
                    "output_text",
                    None
                )

                if (
                    not isinstance(texto, str)
                    or not texto.strip()
                ):
                    raise ErrorPuenteSDK(
                        "Respuesta final inválida."
                    )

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

            if len(llamadas) > 3:
                raise ErrorPuenteSDK(
                    "Demasiadas llamadas simultáneas."
                )

            # Conservar los elementos de salida
            # y los call_id originales del modelo.
            solicitud["input"].extend(
                elementos
            )

            for llamada in llamadas:

                nombre = llamada.get("name")
                argumentos = llamada.get(
                    "arguments"
                )
                call_id = llamada.get(
                    "call_id"
                )

                if (
                    not isinstance(nombre, str)
                    or not isinstance(argumentos, str)
                    or not isinstance(call_id, str)
                    or not call_id
                    or call_id in ids
                ):
                    raise ErrorPuenteSDK(
                        "Llamada de herramienta inválida."
                    )

                ids.add(call_id)

                
                resultado = (
                    ejecutar_herramienta_unificada(
                        nombre=nombre,
                        argumentos=argumentos,
                        contexto=self.contexto,
                        cliente_id=self.cliente_id,

                        # Fuentes de datos fijadas
                        # por el backend, nunca
                        # por el mensaje del cliente.
                        read_provider=(
                            ejecutar_lectura_demo
                        ),
                        consumption_provider=(
                            proveedor_consumo_demo
                        )
                    )
                )

                try:
                    datos = json.loads(resultado)
                    correcto = (
                        isinstance(datos, dict)
                        and datos.get("ok") is True
                    )
                except (ValueError, TypeError):
                    correcto = False

                nombres_publicos = {
                    "consultar_deuda",
                    "consultar_ultimo_reclamo",
                    "consultar_comparacion_consumo",
                    "preparar_borrador_reclamo",
                    "consultar_borrador_reclamo"
                }

                self.eventos.append({
                    "herramienta": (
                        nombre if nombre in nombres_publicos
                        else "herramienta_rechazada"
                    ),
                    "resultado": (
                        "correcto"
                        if correcto
                        else "rechazado_o_error"
                    )
                })

                # Si hay una llamada rechazada,
                # terminamos el turno sin confiar
                # una confirmación al modelo.
                if not correcto:
                    return (
                        "No pude completar una de las "
                        "operaciones solicitadas de "
                        "forma segura. No se realizó "
                        "ningún registro mediante "
                        "esa operación."
                    )

                solicitud["input"].append({
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": resultado
                })

        raise ErrorPuenteSDK(
            "Se superó el límite de ciclos."
        )
