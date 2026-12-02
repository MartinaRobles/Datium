
import json

from modules.complaint_draft_v2 import (
    TIPOS_PERMITIDOS,
    crear_borrador
)


# -----------------------------------------
# DEFINICIONES PARA RESPONSES API
# -----------------------------------------

HERRAMIENTAS_RECLAMOS = [
    {
        "type": "function",
        "name": "preparar_borrador_reclamo",
        "description": (
            "Prepara un borrador de reclamo con "
            "datos ficticios. No guarda en SQLite. "
            "Úsala cuando el cliente haya indicado "
            "tipo, descripción y ubicación."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "tipo": {
                    "type": "string",
                    "enum": list(TIPOS_PERMITIDOS)
                },
                "descripcion": {
                    "type": "string"
                },
                "ubicacion": {
                    "type": "string"
                }
            },
            "required": [
                "tipo",
                "descripcion",
                "ubicacion"
            ],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "consultar_borrador_reclamo",
        "description": (
            "Consulta el borrador preparado "
            "en la sesión actual. "
            "No guarda ni modifica solicitudes."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    }
]


def ejecutar_herramienta_reclamo(
    nombre,
    argumentos,
    contexto
):
    """
    Recibe una llamada simulada o real
    de function calling.

    Solo prepara y consulta borradores.
    Nunca escribe en SQLite.
    """

    if not isinstance(contexto, dict):
        return json.dumps({
            "error": "Contexto de sesión inválido"
        })

    permitidas = (
        "preparar_borrador_reclamo",
        "consultar_borrador_reclamo"
    )

    if nombre not in permitidas:
        return json.dumps({
            "error": "Herramienta no autorizada"
        })

    try:
        datos = json.loads(argumentos)

        if not isinstance(datos, dict):
            raise ValueError("Argumentos inválidos")

        if nombre == "preparar_borrador_reclamo":

            claves = {
                "tipo",
                "descripcion",
                "ubicacion"
            }

            if set(datos) != claves:
                raise ValueError("Campos no permitidos")

            # No sobrescribir un borrador activo.
            if contexto.get("v2_tool_borrador") is not None:
                return json.dumps({
                    "error": (
                        "Ya existe un borrador activo. "
                        "Debe revisarse o descartarse "
                        "desde la aplicación."
                    )
                }, ensure_ascii=False)

            borrador = crear_borrador(
                tipo=datos["tipo"],
                descripcion=datos["descripcion"],
                ubicacion=datos["ubicacion"]
            )

            contexto["v2_tool_borrador"] = borrador

            # No enviamos el token al modelo.
            return json.dumps({
                "preparado": True,
                "tipo": borrador["tipo"],
                "descripcion": borrador["descripcion"],
                "ubicacion": borrador["ubicacion"],
                "estado": "pendiente_confirmacion",
                "registrado": False
            }, ensure_ascii=False)

        # Consultar el borrador ya existente.
        if datos != {}:
            raise ValueError("Argumentos no permitidos")

        borrador = contexto.get("v2_tool_borrador")

        if borrador is None:
            return json.dumps({
                "existe": False
            })

        return json.dumps({
            "existe": True,
            "tipo": borrador["tipo"],
            "descripcion": borrador["descripcion"],
            "ubicacion": borrador["ubicacion"],
            "estado": borrador["estado"],
            "registrado": False
        }, ensure_ascii=False)

    except (ValueError, TypeError, KeyError):
        return json.dumps({
            "error": "Datos inválidos para la herramienta"
        })
