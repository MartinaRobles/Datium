
from uuid import uuid4


TIPOS_PERMITIDOS = (
    "Baja presión",
    "Fuga en vía pública",
    "Corte de suministro",
    "Otro problema"
)


def crear_borrador(tipo, descripcion, ubicacion):
    """
    Crea un borrador sin escribir en SQLite.
    """

    if tipo not in TIPOS_PERMITIDOS:
        raise ValueError("Selecciona un tipo válido.")

    if not isinstance(descripcion, str):
        raise ValueError("Descripción inválida.")

    if not isinstance(ubicacion, str):
        raise ValueError("Ubicación inválida.")

    descripcion = descripcion.strip()
    ubicacion = ubicacion.strip()

    if not 10 <= len(descripcion) <= 1000:
        raise ValueError(
            "La descripción debe contener "
            "entre 10 y 1000 caracteres."
        )

    if not 5 <= len(ubicacion) <= 200:
        raise ValueError(
            "La ubicación debe contener "
            "entre 5 y 200 caracteres."
        )

    return {
        "token": str(uuid4()),
        "tipo": tipo,
        "descripcion": descripcion,
        "ubicacion": ubicacion,
        "estado": "pendiente_confirmacion"
    }


def confirmar_borrador(borrador):
    """
    Marca el borrador como confirmado,
    pero NO lo registra todavía.
    """

    if not isinstance(borrador, dict):
        raise ValueError("Borrador inválido.")

    if borrador.get("estado") != "pendiente_confirmacion":
        raise ValueError(
            "Esta solicitud ya fue confirmada "
            "o no está disponible."
        )

    borrador["estado"] = "confirmado_sin_guardar"

    return borrador


def cancelar_borrador(borrador):
    """
    Cancela el borrador sin modificar SQLite.
    """

    if not isinstance(borrador, dict):
        raise ValueError("Borrador inválido.")

    if borrador.get("estado") != "pendiente_confirmacion":
        raise ValueError(
            "No se puede cancelar este borrador."
        )

    borrador["estado"] = "cancelado"

    return borrador
