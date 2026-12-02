
def obtener_estado_solicitud(
    borrador_interfaz=None,
    flujo_chat=None
):
    """
    Devuelve una vista única del registro activo.

    No modifica los borradores originales.
    No consulta ni escribe en SQLite.
    """

    if borrador_interfaz is not None and flujo_chat is not None:
        return {
            "origen": "conflicto",
            "estado": "conflicto",
            "token": None,
            "puede_reiniciar": False
        }

    if borrador_interfaz is not None:

        estado = borrador_interfaz.get("estado")
        token = borrador_interfaz.get("token")

        if estado == "registrado":
            return {
                "origen": "formulario",
                "estado": "registrado",
                "token": token,
                "puede_reiniciar": True
            }

        if estado in (
            "pendiente_confirmacion",
            "confirmado_sin_guardar"
        ):
            return {
                "origen": "formulario",
                "estado": estado,
                "token": token,
                "puede_reiniciar": False
            }

        if estado == "cancelado":
            return {
                "origen": "formulario",
                "estado": "cancelado",
                "token": token,
                "puede_reiniciar": True
            }

        return {
            "origen": "formulario",
            "estado": "desconocido",
            "token": token,
            "puede_reiniciar": False
        }

    if flujo_chat is not None:

        etapa = flujo_chat.get("etapa")
        borrador = flujo_chat.get("borrador") or {}

        if etapa == "guardado_pendiente":
            return {
                "origen": "chat",
                "estado": "guardado_pendiente",
                "token": borrador.get("token"),
                "puede_reiniciar": False
            }

        return {
            "origen": "chat",
            "estado": etapa or "desconocido",
            "token": borrador.get("token"),
            "puede_reiniciar": False
        }

    return {
        "origen": None,
        "estado": "sin_solicitud",
        "token": None,
        "puede_reiniciar": True
    }


def puede_crear_solicitud(
    borrador_interfaz=None,
    flujo_chat=None
):
    """
    Solo permite iniciar cuando no hay
    una operación activa.
    """

    estado = obtener_estado_solicitud(
        borrador_interfaz,
        flujo_chat
    )

    return estado["estado"] == "sin_solicitud"
