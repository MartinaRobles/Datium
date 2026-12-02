
def inicializar_estado_registro(
    contexto,
    borrador_anterior=None
):
    """
    Centraliza el estado de solicitudes.

    Permite migrar un borrador que antes
    estaba guardado por separado.

    No modifica SQLite.
    """

    if not isinstance(contexto, dict):
        raise ValueError(
            "El contexto debe ser un diccionario."
        )

    contexto.setdefault("ultimo_tema", None)
    contexto.setdefault("solicitud_consultada", None)
    contexto.setdefault("flujo_reclamo", None)
    contexto.setdefault("borrador_interfaz", None)

    actual = contexto["borrador_interfaz"]

    # Si hay información antigua, conservarla.
    if borrador_anterior is not None:

        if actual is not None:
            # Evitamos sobrescribir borradores
            # distintos accidentalmente.
            if actual != borrador_anterior:
                raise ValueError(
                    "Se detectaron dos borradores "
                    "diferentes. No se migraron."
                )

        else:
            # Un flujo activo y un borrador antiguo
            # simultáneos requieren revisión.
            if contexto["flujo_reclamo"] is not None:
                raise ValueError(
                    "Hay dos procesos de registro "
                    "activos. No se migraron."
                )

            contexto["borrador_interfaz"] = (
                borrador_anterior
            )

    return contexto


def obtener_estado_registro(contexto):
    """
    Obtiene los dos componentes del registro.
    """

    if not isinstance(contexto, dict):
        raise ValueError("Contexto inválido.")

    return {
        "borrador_interfaz": contexto.get(
            "borrador_interfaz"
        ),
        "flujo_reclamo": contexto.get(
            "flujo_reclamo"
        )
    }
