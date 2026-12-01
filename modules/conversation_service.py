
import logging

from modules.chatbot import procesar_mensaje_ia


logger = logging.getLogger("AquaIA")


def procesar_conversacion(
    mensaje,
    cliente_id,
    estado_solicitud,
    contexto
):
    """
    Punto central para procesar los mensajes
    recibidos por AquaIA.

    Mantiene la lógica existente mientras
    reorganizamos progresivamente el proyecto.
    """

    # ---------------------------------------
    # 1. VALIDAR EL MENSAJE
    # ---------------------------------------

    if not isinstance(mensaje, str):
        return (
            "No recibí tu mensaje correctamente. "
            "¿Puedes escribirlo nuevamente? 💧"
        )

    mensaje = mensaje.strip()

    if not mensaje:
        return (
            "¡Aquí estoy! 💧 "
            "Escríbeme qué necesitas consultar."
        )

    if len(mensaje) > 2000:
        return (
            "Tu mensaje es demasiado largo. "
            "¿Puedes resumirlo un poco?"
        )

    # ---------------------------------------
    # 2. VALIDAR LA SESIÓN DE PRUEBA
    # ---------------------------------------

    if (
        not isinstance(cliente_id, int)
        or isinstance(cliente_id, bool)
        or cliente_id <= 0
    ):
        return (
            "No encuentro una sesión de cliente válida. "
            "Por favor, vuelve a iniciar sesión."
        )

    if (
        not isinstance(estado_solicitud, dict)
        or not isinstance(contexto, dict)
    ):
        return (
            "No pude recuperar el contexto "
            "de la conversación. "
            "Por favor, inicia una nueva sesión."
        )

    # ---------------------------------------
    # 3. PROCESAR LA CONVERSACIÓN
    # ---------------------------------------

    try:
        respuesta = procesar_mensaje_ia(
            texto=mensaje,
            cliente_id=cliente_id,
            estado=estado_solicitud,
            contexto=contexto
        )

        # Validar el resultado del chatbot.
        if not isinstance(respuesta, str):
            raise TypeError(
                "Respuesta del chatbot no válida"
            )

        if not respuesta.strip():
            raise ValueError(
                "Respuesta vacía del chatbot"
            )

        return respuesta

    except Exception as error:

        # Registro técnico sin contenido del
        # mensaje ni identificador del cliente.
        logger.error(
            "Error procesando conversación: %s",
            type(error).__name__
        )

        return (
            "Disculpa, tuve un inconveniente "
            "al procesar tu consulta. 💧\n\n"
            "Puedes intentar nuevamente. "
            "Prefiero avisarte antes que entregarte "
            "información incorrecta."
        )
