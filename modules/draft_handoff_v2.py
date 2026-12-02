
from modules.draft_manager_v2 import (
    verificar_disponibilidad
)
from uuid import UUID

from modules.complaint_draft_v2 import (
    crear_borrador
)


def transferir_borrador_herramienta(
    contexto_herramientas,
    borrador_interfaz,
    flujo_conversacional=None
):
    """
    Transfiere un borrador preparado por
    function calling a la interfaz.

    NO confirma ni guarda en SQLite.
    """

    if not isinstance(contexto_herramientas, dict):
        raise ValueError("Contexto inválido.")

    verificar_disponibilidad(
        borrador_interfaz,
        flujo_conversacional
    )

    origen = contexto_herramientas.get(
        "v2_tool_borrador"
    )

    if not isinstance(origen, dict):
        raise ValueError(
            "No existe un borrador de herramienta."
        )

    if origen.get("estado") != "pendiente_confirmacion":
        raise ValueError(
            "El borrador no está pendiente "
            "de confirmación."
        )

    # Comprobar estructura y campos permitidos.
    campos = {
        "token",
        "tipo",
        "descripcion",
        "ubicacion",
        "estado"
    }

    if set(origen) != campos:
        raise ValueError(
            "El borrador contiene campos inválidos."
        )

    token = origen["token"]

    try:
        if str(UUID(token, version=4)) != token:
            raise ValueError("Token inválido.")
    except (TypeError, AttributeError, ValueError):
        raise ValueError("Token inválido.")

    # Reutilizamos la validación existente.
    validado = crear_borrador(
        origen["tipo"],
        origen["descripcion"],
        origen["ubicacion"]
    )

    # Conservamos el token original.
    # No usamos el nuevo token del validador.
    validado["token"] = token

    # No eliminamos el origen hasta completar
    # todas las comprobaciones.
    contexto_herramientas[
        "v2_tool_borrador"
    ] = None

    return validado
