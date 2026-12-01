
from database.connection import get_connection


def obtener_ultima_solicitud(cliente_id):
    """
    Devuelve la solicitud más reciente
    asociada al cliente.
    """

    conexion = get_connection()

    try:
        fila = conexion.execute(
            """
            SELECT
                id,
                tipo,
                descripcion,
                ubicacion,
                fecha_creacion,
                estado,
                prioridad
            FROM solicitudes
            WHERE cliente_id = ?
            ORDER BY fecha_creacion DESC, id DESC
            LIMIT 1
            """,
            (cliente_id,)
        ).fetchone()

        return dict(fila) if fila else None

    finally:
        conexion.close()


def obtener_solicitud_cliente(cliente_id, solicitud_id):
    """
    Consulta una solicitud solamente si
    pertenece al cliente indicado.
    """

    conexion = get_connection()

    try:
        fila = conexion.execute(
            """
            SELECT
                id,
                tipo,
                descripcion,
                ubicacion,
                fecha_creacion,
                estado,
                prioridad
            FROM solicitudes
            WHERE cliente_id = ?
              AND id = ?
            """,
            (cliente_id, solicitud_id)
        ).fetchone()

        return dict(fila) if fila else None

    finally:
        conexion.close()


def explicar_estado(estado):
    """
    Explicaciones generales para el prototipo.
    No representan estados oficiales de la empresa.
    """

    explicaciones = {
        "recibida": (
            "La solicitud está registrada en "
            "nuestra base de datos de prueba."
        ),
        "en_proceso": (
            "El sistema registra la solicitud "
            "como en proceso, pero no dispongo "
            "de detalles sobre las acciones realizadas."
        ),
        "resuelta": (
            "El sistema registra la solicitud "
            "como resuelta. Esto no sustituye "
            "una confirmación del cliente."
        ),
        "cerrada": (
            "La solicitud figura como cerrada "
            "en la base de datos."
        )
    }

    return explicaciones.get(
        estado,
        "No tengo una explicación verificada "
        "para este estado."
    )


def resumir_solicitud(solicitud):
    """
    Construye una respuesta breve utilizando
    exclusivamente campos consultados.
    """

    if solicitud is None:
        return (
            "No encontré solicitudes asociadas "
            "a tu cuenta para esa consulta."
        )

    return (
        "¡Claro! 💧 Revisé tu solicitud.\n\n"
        f"**Número:** #{solicitud['id']}\n\n"
        f"**Tipo:** {solicitud['tipo']}\n\n"
        f"**Fecha:** {solicitud['fecha_creacion']}\n\n"
        f"**Estado:** {solicitud['estado']}\n\n"
        f"{explicar_estado(solicitud['estado'])}\n\n"
        "No tengo una fecha de resolución "
        "confirmada."
    )


def detallar_solicitud(solicitud):

    if solicitud is None:
        return "No encontré esa solicitud en tu cuenta."

    return (
        f"Estos son los detalles de tu "
        f"solicitud #{solicitud['id']}:\n\n"
        f"- **Tipo:** {solicitud['tipo']}\n"
        f"- **Descripción:** {solicitud['descripcion']}\n"
        f"- **Ubicación:** {solicitud['ubicacion']}\n"
        f"- **Fecha:** {solicitud['fecha_creacion']}\n"
        f"- **Estado:** {solicitud['estado']}\n"
        f"- **Prioridad:** {solicitud['prioridad']}\n\n"
        "Esta información corresponde al "
        "prototipo de AquaIA."
    )


if __name__ == "__main__":

    cliente_id = 3

    solicitud = obtener_ultima_solicitud(cliente_id)

    print("\n--- ÚLTIMA SOLICITUD ---")
    print(resumir_solicitud(solicitud))

    if solicitud:
        print("\n--- DETALLE ---")
        print(detallar_solicitud(solicitud))
