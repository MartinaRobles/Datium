
import os
from importlib import metadata

from modules.openai_real_once_v2 import (
    EjecutorUnaLlamada,
    construir_solicitud,
    MODELO,
    MAX_TOKENS,
    FRASE_AUTORIZACION
)


class ErrorPreparacionReal(ValueError):
    pass


def version_sdk():
    """
    Consulta solo metadatos locales.
    No importa OpenAI ni usa Internet.
    """
    try:
        return metadata.version("openai")
    except metadata.PackageNotFoundError:
        return None


def auditar_primera_llamada():
    """
    Auditoria de solo lectura.

    NO accede a OPENAI_API_KEY.
    NO crea un cliente.
    NO realiza llamadas de red.
    """

    solicitud = construir_solicitud()
    revision = EjecutorUnaLlamada().preparar()

    campos = {
        "model",
        "instructions",
        "input",
        "tools",
        "store",
        "max_output_tokens"
    }

    if set(solicitud) != campos:
        raise ErrorPreparacionReal(
            "La solicitud contiene campos inesperados."
        )

    if solicitud["model"] != MODELO:
        raise ErrorPreparacionReal(
            "Modelo no autorizado."
        )

    if solicitud["tools"] != []:
        raise ErrorPreparacionReal(
            "Hay herramientas activadas."
        )

    if solicitud["store"] is not False:
        raise ErrorPreparacionReal(
            "El almacenamiento esta activado."
        )

    if (
        type(solicitud["max_output_tokens"]) is not int
        or solicitud["max_output_tokens"] != MAX_TOKENS
        or MAX_TOKENS > 200
    ):
        raise ErrorPreparacionReal(
            "Limite de salida no autorizado."
        )

    if (
        not isinstance(solicitud["instructions"], str)
        or not solicitud["instructions"].strip()
    ):
        raise ErrorPreparacionReal(
            "Instrucciones no validas."
        )

    mensajes = solicitud["input"]

    if (
        not isinstance(mensajes, list)
        or len(mensajes) != 1
        or not isinstance(mensajes[0], dict)
        or set(mensajes[0]) != {"role", "content"}
        or mensajes[0]["role"] != "user"
        or not isinstance(mensajes[0]["content"], str)
        or not mensajes[0]["content"].strip()
    ):
        raise ErrorPreparacionReal(
            "Se esperaba una unica pregunta ficticia."
        )

    pregunta = mensajes[0]["content"].lower()

    if (
        "fictici" not in pregunta
        or "cliente_id" in pregunta
        or "contraseña" in pregunta
    ):
        raise ErrorPreparacionReal(
            "La pregunta no corresponde "
            "a la demostracion prevista."
        )

    if revision["ejecucion_real_habilitada"] is not False:
        raise ErrorPreparacionReal(
            "El modo de revision esta habilitado."
        )

    if revision["herramientas"] != 0:
        raise ErrorPreparacionReal(
            "Herramientas inesperadas."
        )

    if (
        not isinstance(FRASE_AUTORIZACION, str)
        or len(FRASE_AUTORIZACION) < 15
    ):
        raise ErrorPreparacionReal(
            "Falta la frase de autorizacion."
        )

    # Si alguien dejó la variable de
    # habilitación activa, se advierte.
    # La auditoría NO ejecuta nada.
    habilitacion_activa = (
        os.environ.get(
            "AQUAIA_ENABLE_REAL_TEST"
        ) == "YES"
    )

    return {
        "auditoria_correcta": True,
        "sdk_instalado": version_sdk() is not None,
        "modelo": MODELO,
        "tokens_maximos": MAX_TOKENS,
        "herramientas": 0,
        "almacenamiento": False,
        "habilitacion_ambiental_activa": (
            habilitacion_activa
        ),
        "llamadas_reales_realizadas": 0,
        "requiere_autorizacion_manual": True
    }
