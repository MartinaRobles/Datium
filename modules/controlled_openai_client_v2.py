
from importlib import metadata

from modules.openai_live_preflight_v2 import (
    SimuladorPreflight,
    PREGUNTA_FICTICIA,
    INSTRUCCIONES
)


class ConexionRealBloqueada(RuntimeError):
    pass


MODELO_PREVISTO = "gpt-4.1-mini"

MAX_OUTPUT_TOKENS = 120
TIMEOUT_SEGUNDOS = 10.0
MAX_REINTENTOS = 0


def version_sdk_instalado():
    """
    Consulta metadatos locales del paquete.

    No importa OpenAI.
    No contacta Internet.
    """

    try:
        return metadata.version("openai")
    except metadata.PackageNotFoundError:
        return None


def configuracion_controlada():
    return {
        "modelo": MODELO_PREVISTO,
        "timeout_segundos": TIMEOUT_SEGUNDOS,
        "max_reintentos": MAX_REINTENTOS,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "conexion_real_habilitada": False,
        "solicitudes_reales_permitidas": 0
    }


def preparar_solicitud_controlada():
    """
    Prepara una unica pregunta sintetica.

    No lee OPENAI_API_KEY.
    No utiliza datos de clientes reales.
    No incluye herramientas.
    """

    return {
        "model": MODELO_PREVISTO,
        "instructions": INSTRUCCIONES,
        "input": [{
            "role": "user",
            "content": PREGUNTA_FICTICIA
        }],
        "tools": [],
        "store": False,
        "max_output_tokens": MAX_OUTPUT_TOKENS
    }


def crear_cliente_openai_real():
    """
    Barrera explicita.

    No basta cambiar una variable
    de entorno para activar OpenAI.

    Una futura version requerira
    una implementacion revisada y
    autorizada por separado.
    """

    raise ConexionRealBloqueada(
        "OpenAI real permanece desactivado. "
        "No se ha creado ningun cliente."
    )


def ejecutar_cliente_controlado(
    simulador=None
):
    """
    Ejecuta exclusivamente un simulador
    local de tipo exacto.

    No recibe clientes SDK reales.
    """

    if simulador is None:
        simulador = SimuladorPreflight()

    if type(simulador) is not SimuladorPreflight:
        raise ConexionRealBloqueada(
            "Solo se admite el simulador "
            "local autorizado."
        )

    solicitud = preparar_solicitud_controlada()

    respuesta = simulador.responses.create(
        **solicitud
    )

    if (
        getattr(respuesta, "status", None)
        != "completed"
    ):
        raise ConexionRealBloqueada(
            "La respuesta no se completo."
        )

    texto = getattr(
        respuesta, "output_text", None
    )

    if (
        not isinstance(texto, str)
        or not texto.strip()
    ):
        raise ConexionRealBloqueada(
            "La respuesta no contiene texto "
            "valido."
        )

    return {
        "modo": "mock",
        "respuesta": texto,
        "llamadas_simuladas": len(
            simulador.llamadas
        ),
        "llamadas_reales": 0,
        "modelo_previsto": MODELO_PREVISTO
    }
