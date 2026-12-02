
import json
import logging

from modules.billing import obtener_deuda_cliente
from modules.request_tracking import (
    obtener_ultima_solicitud,
    explicar_estado
)


logger = logging.getLogger("AquaIA.herramientas")


def definicion(nombre, descripcion):
    """
    Herramientas sin argumentos proporcionados
    por la IA. El cliente lo determina Python.
    """
    return {
        "type": "function",
        "name": nombre,
        "description": descripcion,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    }


HERRAMIENTAS_ADICIONALES = [
    definicion(
        "consultar_deuda",
        "Consulta el total pendiente de pago "
        "del cliente ficticio de la sesión."
    ),
    definicion(
        "consultar_ultimo_reclamo",
        "Consulta la última solicitud o reclamo "
        "del cliente ficticio de la sesión."
    )
]


def ejecutar_herramienta_adicional(
    nombre,
    argumentos,
    cliente_id
):
    """
    Ejecuta únicamente consultas autorizadas.

    No recibe ni permite modificar cliente_id
    desde los argumentos de la IA.
    """

    permitidas = {
        "consultar_deuda",
        "consultar_ultimo_reclamo"
    }

    if nombre not in permitidas:
        return None

    if type(cliente_id) is not int or cliente_id <= 0:
        return json.dumps({
            "error": "Sesión de prueba inválida"
        })

    try:
        if json.loads(argumentos) != {}:
            return json.dumps({
                "error": "Argumentos no permitidos"
            })

        if nombre == "consultar_deuda":

            deuda = obtener_deuda_cliente(cliente_id)

            return json.dumps({
                "tipo": "deuda",
                "monto_pendiente_clp": deuda,
                "moneda": "CLP",
                "origen": "SQLite - datos ficticios",
                "nota": (
                    "Es un total registrado en la "
                    "base de pruebas, no un pago "
                    "confirmado ni una deuda real."
                )
            }, ensure_ascii=False)

        if nombre == "consultar_ultimo_reclamo":

            solicitud = obtener_ultima_solicitud(cliente_id)

            if solicitud is None:
                return json.dumps({
                    "encontrada": False,
                    "mensaje": (
                        "No hay solicitudes registradas "
                        "para este cliente de prueba."
                    )
                }, ensure_ascii=False)

            return json.dumps({
                "encontrada": True,
                "numero": solicitud["id"],
                "tipo": solicitud["tipo"],
                "fecha": solicitud["fecha_creacion"],
                "estado": solicitud["estado"],
                "explicacion_estado": explicar_estado(
                    solicitud["estado"]
                ),
                "origen": "SQLite - datos ficticios",
                "fecha_resolucion_confirmada": None
            }, ensure_ascii=False, default=str)

    except (
        ValueError,
        TypeError,
        KeyError,
        Exception
    ) as error:
        logger.error(
            "Error en herramienta %s: %s",
            nombre,
            type(error).__name__
        )
        return json.dumps({
            "error": "Consulta temporalmente no disponible"
        })
