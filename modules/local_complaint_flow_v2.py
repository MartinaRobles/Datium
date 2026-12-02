
from modules.draft_manager_v2 import (
    verificar_disponibilidad
)
import unicodedata

from modules.complaint_draft_v2 import (
    TIPOS_PERMITIDOS,
    crear_borrador,
    confirmar_borrador
)
from modules.secure_complaints_v2 import (
    guardar_solicitud_segura,
    consultar_operacion
)


def normalizar(texto):
    texto = texto.lower().strip()
    texto = unicodedata.normalize("NFD", texto)

    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


def menu_tipos():
    opciones = [
        f"{i}. {tipo}"
        for i, tipo in enumerate(TIPOS_PERMITIDOS, 1)
    ]

    return (
        "¡Claro! 💧 ¿Qué problema necesitas "
        "reportar?\n\n"
        + "\n".join(opciones)
        + "\n\nPuedes responder con el número."
    )


def procesar_reclamo_local(
    mensaje,
    contexto,
    cliente_id,
    borrador_interfaz=None
):
    """
    Gestiona un reclamo por conversación.

    Devuelve None si el mensaje no pertenece
    a este flujo.

    El contexto conserva el estado mientras
    dure la sesión de Streamlit.
    """

    if not isinstance(mensaje, str):
        return None

    if not isinstance(contexto, dict):
        return "No pude recuperar la conversación."

    texto = normalizar(mensaje)

    flujo = contexto.get("flujo_reclamo")

    # Iniciar solamente por una petición clara.
    if flujo is None:

        inicio = (
            "registrar un reclamo",
            "registrar reclamo",
            "quiero reclamar",
            "hacer un reclamo",
            "crear una solicitud",
            "registrar una solicitud"
        )

        if not any(frase in texto for frase in inicio):
            return None

        
        # No iniciar un segundo reclamo
        # si ya existe un borrador en la interfaz.
        try:
            verificar_disponibilidad(
                borrador_actual=borrador_interfaz,
                flujo_actual=flujo
            )

        except ValueError:
            return (
                "Ya tienes una solicitud en "
                "preparación. 💧\n\n"
                "Para evitar registros duplicados, "
                "termina o cancela el borrador "
                "que aparece en el formulario "
                "antes de iniciar otro reclamo."
            )


        contexto["flujo_reclamo"] = {
            "etapa": "tipo"
        }

        return menu_tipos()
    
    # ----------------------------------------
    # CANCELACIÓN SEGURA
    # ----------------------------------------

    if texto in ("cancelar", "cancelar reclamo"):

        # Si ya intentamos guardar, primero
        # verificamos qué ocurrió en SQLite.
        if flujo["etapa"] == "guardado_pendiente":

            token = flujo["borrador"]["token"]

            try:
                operacion = consultar_operacion(
                    cliente_id,
                    token
                )

            except Exception:
                # No sabemos si se guardó.
                # Conservamos el estado pendiente.
                return (
                    "No pude verificar si el reclamo "
                    "quedó registrado. 💧\n\n"
                    "Para evitar información incorrecta, "
                    "no puedo confirmar su cancelación. "
                    "Escribe **verificar registro** "
                    "para consultar nuevamente."
                )

            if operacion is not None:

                numero = operacion["solicitud_id"]

                contexto["flujo_reclamo"] = None
                contexto["ultimo_tema"] = "solicitudes"
                contexto["solicitud_consultada"] = numero

                return (
                    "Revisé la base de datos. 💧\n\n"
                    "Tu solicitud ya había sido "
                    f"registrada con el número **#{numero}**.\n\n"
                    "Cancelar esta conversación no "
                    "elimina una solicitud registrada."
                )

            contexto["flujo_reclamo"] = None

            return (
                "No encontré un registro confirmado "
                "para esta operación en la base "
                "de datos de prueba. 💧\n\n"
                "Cancelé el proceso de registro."
            )

        # Cancelación antes de intentar guardar.
        contexto["flujo_reclamo"] = None

        return (
            "De acuerdo. 💧 Cancelé el borrador "
            "antes de intentar registrarlo."
        )


    etapa = flujo["etapa"]


    # ----------------------------------------
    # VERIFICAR REGISTRO PENDIENTE
    # ----------------------------------------

    preguntas_verificacion = (
        "verificar registro",
        "se registro mi reclamo",
        "se guardo mi solicitud",
        "quedo registrado",
        "que paso con mi reclamo"
    )

    if (
        etapa == "guardado_pendiente"
        and texto in preguntas_verificacion
    ):

        token = flujo["borrador"]["token"]

        try:
            operacion = consultar_operacion(
                cliente_id,
                token
            )

        except Exception:
            return (
                "Todavía no puedo verificar "
                "el registro en SQLite. 💧\n\n"
                "Conservaré los datos de esta "
                "conversación para que puedas "
                "intentarlo nuevamente."
            )

        if operacion is not None:

            numero = operacion["solicitud_id"]

            contexto["flujo_reclamo"] = None
            contexto["ultimo_tema"] = "solicitudes"
            contexto["solicitud_consultada"] = numero

            return (
                "¡Ya pude comprobarlo! 💧\n\n"
                "La solicitud está registrada "
                f"con el número **#{numero}**.\n\n"
                "No fue necesario registrar "
                "otra solicitud."
            )

        return (
            "La operación aún no aparece "
            "como registrada en SQLite. 💧\n\n"
            "Si quieres reintentar el guardado "
            "con el mismo token, escribe "
            "**confirmar**. También puedes "
            "escribir **cancelar**."
        )


    if etapa == "tipo":

        tipo = None

        if texto in ("1", "2", "3", "4"):
            tipo = TIPOS_PERMITIDOS[int(texto) - 1]

        else:
            for opcion in TIPOS_PERMITIDOS:
                if normalizar(opcion) == texto:
                    tipo = opcion
                    break

        if tipo is None:
            return (
                "No reconocí el tipo de problema.\n\n"
                + menu_tipos()
            )

        flujo["tipo"] = tipo
        flujo["etapa"] = "descripcion"

        return (
            f"Entendido: **{tipo}**. 💧\n\n"
            "Cuéntame qué está ocurriendo. "
            "Necesito una descripción de al menos "
            "10 caracteres."
        )

    if etapa == "descripcion":

        descripcion = mensaje.strip()

        if not 10 <= len(descripcion) <= 1000:
            return (
                "Necesito una descripción de entre "
                "10 y 1000 caracteres. "
                "¿Puedes contarme un poco más?"
            )

        flujo["descripcion"] = descripcion
        flujo["etapa"] = "ubicacion"

        return (
            "Gracias por explicarlo. 💧\n\n"
            "¿En qué ubicación ocurre el problema? "
            "Para esta prueba utiliza una "
            "ubicación completamente ficticia."
        )

    if etapa == "ubicacion":

        ubicacion = mensaje.strip()

        if not 5 <= len(ubicacion) <= 200:
            return (
                "Indica una ubicación de entre "
                "5 y 200 caracteres."
            )

        try:
            borrador = crear_borrador(
                flujo["tipo"],
                flujo["descripcion"],
                ubicacion
            )
        except ValueError:
            return (
                "No pude validar los datos. "
                "Revisa la ubicación e inténtalo otra vez."
            )

        flujo["borrador"] = borrador
        flujo["etapa"] = "confirmacion"

        return (
            "💧 **Revisa tu solicitud:**\n\n"
            f"**Tipo:** {borrador['tipo']}\n\n"
            f"**Descripción:** "
            f"{borrador['descripcion']}\n\n"
            f"**Ubicación:** "
            f"{borrador['ubicacion']}\n\n"
            "¿Confirmas que quieres registrarla "
            "en la base de datos de prueba?\n\n"
            "Responde **confirmar**, **editar** "
            "o **cancelar**."
        )

    if etapa in ("confirmacion", "guardado_pendiente"):

        if texto == "editar":
            if etapa == "guardado_pendiente":
                return (
                    "Antes de modificar este reclamo, "
                    "necesitamos comprobar si ya fue registrado. "
                    "Escribe **verificar registro**."
                )
            contexto["flujo_reclamo"] = {
                "etapa": "tipo"
            }
            return (
                "De acuerdo, prepararemos "
                "un nuevo borrador.\n\n"
                + menu_tipos()
            )

        if texto != "confirmar":
            return (
                "Para registrar la solicitud "
                "escribe **confirmar**. "
                "También puedes escribir "
                "**editar** o **cancelar**."
            )

        borrador = flujo["borrador"]

        if etapa == "confirmacion":
            confirmar_borrador(borrador)
            flujo["etapa"] = "guardado_pendiente"

        try:
            resultado = guardar_solicitud_segura(
                cliente_id=cliente_id,
                borrador=borrador
            )

        except Exception:
            # Conservar el token original para
            # reintentar sin duplicar la operación.
            return (
                "No pude verificar el resultado "
                "del registro. 💧\n\n"
                "Puedes escribir **confirmar** "
                "nuevamente para consultar o "
                "reintentar la misma operación. "
                "También puedes escribir **cancelar**."
            )

        numero = resultado["solicitud_id"]

        contexto["flujo_reclamo"] = None
        contexto["ultimo_tema"] = "solicitudes"
        contexto["solicitud_consultada"] = numero

        return (
            "💧 **Solicitud registrada correctamente.**\n\n"
            f"Tu número de solicitud es **#{numero}**.\n\n"
            "Este registro corresponde solamente "
            "a los datos ficticios de AquaIA."
        )

    return "No pude continuar el registro."
