
from modules.complaint_draft_v2 import (
    crear_borrador
)


def verificar_disponibilidad(
    borrador_actual,
    flujo_actual
):
    """
    Comprueba si es posible preparar
    un nuevo borrador.

    No modifica datos ni sesiones.
    """

    if borrador_actual is not None:
        raise ValueError(
            "Ya existe un borrador en la interfaz. "
            "Termina ese proceso antes de crear otro."
        )

    if flujo_actual is not None:
        raise ValueError(
            "Ya existe un reclamo conversacional "
            "en curso. Termínalo antes de continuar."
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
