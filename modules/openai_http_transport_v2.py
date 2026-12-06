
import json

from modules.controlled_openai_client_v2 import (
    preparar_solicitud_controlada
)


class TransporteAquaIABloqueado(RuntimeError):
    pass


RESPUESTA_FICTICIA = (
    "¡Hola! Soy AquaIA. Puedo orientarte "
    "sobre facturación, consumo de agua "
    "y solicitudes de demostración. "
    "Todos los datos son ficticios."
)


def crear_respuesta_http_ficticia():
    """
    Cuerpo de respuesta compatible con
    la estructura de Responses API.
    """

    return {
        "id": "resp_aquaia_ficticia",
        "object": "response",
        "created_at": 1770000000,
        "status": "completed",
        "model": "gpt-4.1-mini",
        "output": [
            {
                "id": "msg_aquaia_ficticio",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [
                    {
                        "type": "output_text",
                        "text": RESPUESTA_FICTICIA,
                        "annotations": []
                    }
                ]
            }
        ],
        "store": False,
        "usage": {
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0
        }
    }


def ejecutar_transporte_simulado(
    modo="mock",
    estado_http=200
):
    """
    Ejecuta el SDK oficial sobre un
    transporte HTTP en memoria.

    NO utiliza OPENAI_API_KEY.
    NO utiliza un servidor real.
    NO realiza llamadas externas.
    """

    if modo != "mock":
        raise TransporteAquaIABloqueado(
            "Modo real no autorizado."
        )

    if type(estado_http) is not int or estado_http not in (
        200, 401, 429, 500
    ):
        raise ValueError(
            "Estado HTTP de prueba no permitido."
        )

    try:
        import httpx2
        from openai import OpenAI, APIStatusError
    except ImportError as error:
        raise TransporteAquaIABloqueado(
            "Instala o actualiza el SDK "
            "oficial de OpenAI para esta prueba."
        ) from error

    solicitud = preparar_solicitud_controlada()

    registros = []

    def responder_http(request):

        # Nunca permitimos otros destinos
        # ni otros endpoints de la API.
        if (
            request.method != "POST"
            or request.url.scheme != "https"
            or request.url.host != "aquaia.invalid"
            or request.url.path != "/v1/responses"
        ):
            raise TransporteAquaIABloqueado(
                "Destino HTTP no autorizado."
            )

        cuerpo = json.loads(
            request.content.decode("utf-8")
        )

        if (
            cuerpo.get("model")
            != solicitud["model"]
            or cuerpo.get("store") is not False
            or cuerpo.get("tools") != []
            or cuerpo.get("input")
            != solicitud["input"]
            or cuerpo.get("max_output_tokens")
            != solicitud["max_output_tokens"]
        ):
            raise TransporteAquaIABloqueado(
                "Solicitud fuera de la prueba."
            )

        # Registrar solo metadatos seguros.
        registros.append({
            "metodo": request.method,
            "ruta": request.url.path,
            "store": cuerpo["store"],
            "herramientas": len(
                cuerpo["tools"]
            ),
            "max_output_tokens": (
                cuerpo["max_output_tokens"]
            )
        })

        if estado_http == 200:
            return httpx2.Response(
                200,
                request=request,
                json=crear_respuesta_http_ficticia()
            )

        mensajes = {
            401: "Autenticacion simulada rechazada",
            429: "Limite simulado alcanzado",
            500: "Error simulado del servicio"
        }

        return httpx2.Response(
            estado_http,
            request=request,
            json={
                "error": {
                    "message": mensajes[estado_http],
                    "type": "aquaia_test_error",
                    "code": "simulated_error"
                }
            }
        )

    transporte = httpx2.MockTransport(
        responder_http
    )

    # El SDK recibe solo este cliente HTTP
    # en memoria. No hay transporte de red.
    with httpx2.Client(
        transport=transporte,
        trust_env=False,
        follow_redirects=False
    ) as http_cliente:

        with OpenAI(
            api_key="CLAVE_FICTICIA_NO_VALIDA",
            base_url="https://aquaia.invalid/v1",
            http_client=http_cliente,
            max_retries=0,
            timeout=10.0
        ) as sdk:

            try:
                respuesta = sdk.responses.create(
                    **solicitud
                )

            except APIStatusError as error:
                return {
                    "correcto": False,
                    "estado_http": error.status_code,
                    "llamadas_interceptadas": len(
                        registros
                    ),
                    "llamadas_reales": 0,
                    "respuesta": None
                }

    if (
        getattr(respuesta, "status", None)
        != "completed"
    ):
        raise TransporteAquaIABloqueado(
            "La respuesta no se completo."
        )

    texto = getattr(
        respuesta,
        "output_text",
        None
    )

    if (
        not isinstance(texto, str)
        or not texto.strip()
    ):
        raise TransporteAquaIABloqueado(
            "Respuesta SDK invalida."
        )

    if texto != RESPUESTA_FICTICIA:
        raise TransporteAquaIABloqueado(
            "Contenido inesperado."
        )

    return {
        "correcto": True,
        "estado_http": 200,
        "llamadas_interceptadas": len(
            registros
        ),
        "llamadas_reales": 0,
        "respuesta": texto,
        "metadatos": registros
    }
