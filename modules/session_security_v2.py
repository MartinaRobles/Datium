
class ErrorSeguridadSesion(Exception):
    """
    Indica que la sesión no cumple
    las condiciones de seguridad.
    """
    pass


def validar_cliente_sesion(
    contexto,
    cliente_id
):
    """
    Vincula un contexto al cliente ficticio.

    Una vez vinculado, no permite utilizarlo
    con otro cliente.

    No modifica SQLite ni realiza
    autenticación real.
    """

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ErrorSeguridadSesion(
            "Identificador de cliente inválido."
        )

    if not isinstance(contexto, dict):
        raise ErrorSeguridadSesion(
            "Contexto de sesión inválido."
        )

    cliente_anterior = contexto.get(
        "cliente_sesion_id"
    )

    if cliente_anterior is None:

        # Rechazamos una migración ambigua:
        # no asignamos un cliente nuevo a
        # una conversación antigua con datos.
        if (
            contexto.get("flujo_reclamo") is not None
            or contexto.get("borrador_interfaz") is not None
            or contexto.get("solicitud_consultada") is not None
        ):
            raise ErrorSeguridadSesion(
                "Hay información previa sin "
                "cliente de sesión verificado."
            )

        contexto["cliente_sesion_id"] = cliente_id
        return True

    if (
        type(cliente_anterior) is not int
        or cliente_anterior != cliente_id
    ):
        raise ErrorSeguridadSesion(
            "La sesión corresponde a otro cliente."
        )

    return True
