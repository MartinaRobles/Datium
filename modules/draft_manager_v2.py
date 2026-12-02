
from modules.request_state_v2 import (
    puede_crear_solicitud
)
from modules.complaint_draft_v2 import (
    crear_borrador
)



def verificar_disponibilidad(
    borrador_actual,
    flujo_actual
):
    """
    Consulta el estado centralizado antes
    de permitir un nuevo borrador.
    """

    if not puede_crear_solicitud(
        borrador_actual,
        flujo_actual
    ):
        raise ValueError(
            "Ya existe una solicitud activa "
            "o pendiente de resolución. "
            "Termina ese proceso antes "
            "de iniciar otro."
        )

    return True



def preparar_borrador_compartido(
    tipo,
    descripcion,
    ubicacion,
    borrador_actual=None,
    flujo_actual=None
):
    """
    Valida el estado actual y prepara
    un borrador nuevo.

    NO confirma y NO guarda en SQLite.
    """

    verificar_disponibilidad(
        borrador_actual,
        flujo_actual
    )

    return crear_borrador(
        tipo,
        descripcion,
        ubicacion
    )
