
import re

from modules.request_tracking import (
    obtener_ultima_solicitud,
    obtener_solicitud_cliente,
    resumir_solicitud,
    detallar_solicitud
)

from modules.conversation_followup import (
    interpretar_confirmacion
)


def procesar_consulta_seguimiento(
    texto,
    cliente_id,
    contexto
):
    """
    Procesa preguntas relacionadas con
    el seguimiento de solicitudes.

    Devuelve None cuando no corresponde
    atender el mensaje.
    """

    pregunta = texto.lower().strip()

    es_consulta_solicitud = any(
        expresion in pregunta
        for expresion in [
            "mi reclamo",
            "mi solicitud",
            "mis reclamos",
            "mis solicitudes",
            "último reclamo",
            "ultima solicitud",
            "estado del reclamo",
            "estado de la solicitud",
            "seguimiento del reclamo",
            "seguimiento de solicitud"
        ]
    )

    numero = re.search(
        r"(?:solicitud|reclamo|reporte)"
        r"\s*(?:número|numero|n°|#)?\s*#?(\d+)",
        pregunta
    )

    # Consulta por número específico.
    if numero:
        solicitud_id = int(numero.group(1))

        solicitud = obtener_solicitud_cliente(
            cliente_id,
            solicitud_id
        )

        if solicitud is None:
            return (
                "No encontré una solicitud con ese "
                "número asociada a tu cuenta."
            )

        contexto["solicitud_consultada"] = solicitud_id
        contexto["ultimo_tema"] = "solicitudes"
        contexto["oferta_pendiente"] = None

        return resumir_solicitud(solicitud)

    # Consulta sobre la última solicitud.
    if es_consulta_solicitud:

        if "mis solicitudes" in pregunta or "mis reclamos" in pregunta:
            # Dejamos que el módulo anterior
            # muestre el listado completo.
            return None

        solicitud = obtener_ultima_solicitud(cliente_id)

        if solicitud is None:
            return (
                "Todavía no encuentro solicitudes "
                "asociadas a tu cuenta de prueba."
            )

        contexto["solicitud_consultada"] = solicitud["id"]
        contexto["ultimo_tema"] = "solicitudes"
        contexto["oferta_pendiente"] = "detalle_solicitud"

        return (
            resumir_solicitud(solicitud)
            + "\n\n¿Quieres revisar sus detalles?"
        )

    # Continuación de una consulta anterior.
    if contexto.get("oferta_pendiente") == "detalle_solicitud":

        confirmacion = interpretar_confirmacion(texto)

        pide_detalles = any(
            frase in pregunta
            for frase in [
                "detalle",
                "más información",
                "mas informacion",
                "muéstrame",
                "muestrame"
            ]
        )

        if confirmacion is False:
            contexto["oferta_pendiente"] = None
            return "¡De acuerdo! ¿En qué más puedo ayudarte?"

        if confirmacion is True or pide_detalles:

            contexto["oferta_pendiente"] = None

            solicitud_id = contexto.get(
                "solicitud_consultada"
            )

            if solicitud_id is None:
                return (
                    "No tengo una solicitud seleccionada. "
                    "¿Quieres consultar tu último reclamo?"
                )

            solicitud = obtener_solicitud_cliente(
                cliente_id,
                solicitud_id
            )

            return detallar_solicitud(solicitud)

    return None
