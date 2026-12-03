
import os
from unittest.mock import Mock

from modules.openai_sdk_mock_bridge_v2 import (
    PuenteSDKMockV2
)


class ActivacionOpenAIBloqueada(RuntimeError):
    pass


MODOS_PERMITIDOS = frozenset({
    "disabled",
    "mock"
})


def modo_openai_configurado():
    """
    Lee la configuracion sin crear
    clientes ni realizar conexiones.
    """

    modo = os.environ.get(
        "AQUAIA_OPENAI_MODE",
        "disabled"
    )

    return modo.strip().lower()


def verificar_modo(modo):
    """
    El modo live permanece prohibido.

    Un error de configuracion nunca
    debe activar llamadas reales.
    """

    if modo not in MODOS_PERMITIDOS:
        raise ActivacionOpenAIBloqueada(
            "Modo OpenAI no autorizado."
        )

    return modo


def crear_puente_controlado(
    cliente_id,
    contexto,
    cliente_mock=None,
    modo=None
):
    """
    Construye un puente exclusivamente
    para pruebas offline.

    No importa el SDK de OpenAI.
    No crea conexiones de red.
    """

    if modo is None:
        modo = modo_openai_configurado()

    modo = verificar_modo(modo)

    if modo == "disabled":
        raise ActivacionOpenAIBloqueada(
            "OpenAI esta desactivado."
        )

    if not isinstance(cliente_mock, Mock):
        raise ActivacionOpenAIBloqueada(
            "El modo mock requiere "
            "un cliente simulado."
        )

    return PuenteSDKMockV2(
        cliente_id=cliente_id,
        contexto=contexto,
        cliente_mock=cliente_mock
    )


def estado_activacion():
    """
    Devuelve solo informacion tecnica.

    No expone API keys ni credenciales.
    """

    modo = modo_openai_configurado()

    return {
        "modo": modo,
        "modo_autorizado": (
            modo in MODOS_PERMITIDOS
        ),
        "llamadas_reales_habilitadas": False,
        "datos": "sinteticos"
    }
