
import json
import logging

from modules.ai_tools_v2 import (
    ejecutar_herramienta_adicional
)
from modules.ai_complaint_tools_v2 import (
    HERRAMIENTAS_RECLAMOS,
    ejecutar_herramienta_reclamo
)
from modules.variation_analysis import (
    responder_comparacion_consistente
)
from modules.session_security_v2 import (
    validar_cliente_sesion
)


logger = logging.getLogger("AquaIA.tools")


def herramienta_sin_argumentos(nombre, descripcion):
    return {
        "type": "function",
        "name": nombre,
        "description": descripcion,
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        }
    }


HERRAMIENTAS_LECTURA = [
    herramienta_sin_argumentos(
        "consultar_deuda",
        "Consulta la deuda del cliente autenticado."
    ),
    herramienta_sin_argumentos(
        "consultar_ultimo_reclamo",
        "Consulta su ultima solicitud registrada."
    ),
    herramienta_sin_argumentos(
        "consultar_comparacion_consumo",
        "Consulta su comparacion mensual de consumo."
    )
]


# Definiciones preparadas para Responses API.
# Reutilizamos las definiciones de reclamos.
HERRAMIENTAS_UNIFICADAS_V2 = (
    HERRAMIENTAS_LECTURA
    + HERRAMIENTAS_RECLAMOS
)


NOMBRES_PERMITIDOS = {
    herramienta["name"]
    for herramienta in HERRAMIENTAS_UNIFICADAS_V2
}


def serializar(resultado):
    return json.dumps(
        resultado,
        ensure_ascii=False
    )


def error_seguro(codigo):
    return serializar({
        "ok": False,
        "error": codigo
    })


def interpretar_argumentos(argumentos):

    if not isinstance(argumentos, str):
        raise ValueError("argumentos_invalidos")

    datos = json.loads(argumentos)

    if not isinstance(datos, dict):
        raise ValueError("argumentos_invalidos")

    # El modelo no puede elegir a qué
    # cliente pertenece la operación.
    if "cliente_id" in datos:
        raise ValueError("cliente_no_autorizado")

    return datos


def ejecutar_herramienta_unificada(
    nombre,
    argumentos,
    contexto,
    cliente_id,
    consumption_provider=None,
    read_provider=None
):
    """
    Entrada unica para function calling.

    - Cliente identificado por el backend.
    - No ejecuta herramientas desconocidas.
    - No registra solicitudes.
    - No realiza llamadas a OpenAI.
    """

    if (
        type(cliente_id) is not int
        or cliente_id <= 0
        or not isinstance(contexto, dict)
        or contexto.get("cliente_sesion_id") != cliente_id
    ):
        return error_seguro("sesion_no_autorizada")

    try:
        validar_cliente_sesion(
            contexto,
            cliente_id
        )
    except Exception:
        return error_seguro("sesion_no_autorizada")

    if nombre not in NOMBRES_PERMITIDOS:
        return error_seguro("herramienta_no_autorizada")

    try:
        datos = interpretar_argumentos(argumentos)
    except (ValueError, TypeError):
        return error_seguro("argumentos_invalidos")

    # Las consultas de lectura no aceptan
    # argumentos proporcionados por el modelo.
    if nombre in (
        "consultar_deuda",
        "consultar_ultimo_reclamo",
        "consultar_comparacion_consumo",
        "consultar_borrador_reclamo"
    ):
        if datos:
            return error_seguro("argumentos_no_permitidos")

    try:

        # --------------------------------
        # FACTURACIÓN Y SEGUIMIENTO
        # --------------------------------
        if nombre in (
            "consultar_deuda",
            "consultar_ultimo_reclamo"
        ):
            
            lector = (
                read_provider
                if read_provider is not None
                else ejecutar_herramienta_adicional
            )

            salida = lector(
                nombre=nombre,
                argumentos="{}",
                cliente_id=cliente_id
            )

            respuesta = json.loads(salida)

            if not isinstance(respuesta, dict):
                return error_seguro("respuesta_invalida")

            if "error" in respuesta:
                return error_seguro("consulta_fallida")

            return serializar({
                "ok": True,
                "herramienta": nombre,
                "datos": respuesta
            })

        # --------------------------------
        # CONSUMO MENSUAL
        # --------------------------------
        if nombre == "consultar_comparacion_consumo":

            # Nueva vía estructurada.
            # Solo se utiliza si el backend
            # proporcionó explícitamente
            # un proveedor autorizado.
            if consumption_provider is not None:

                datos_estructurados = (
                    consumption_provider(cliente_id)
                )

                if not isinstance(
                    datos_estructurados, dict
                ):
                    return error_seguro(
                        "respuesta_invalida"
                    )

                if (
                    datos_estructurados.get(
                        "cliente_id"
                    ) != cliente_id
                ):
                    return error_seguro(
                        "datos_de_otro_cliente"
                    )

                return serializar({
                    "ok": True,
                    "herramienta": nombre,
                    "datos": {
                        "periodo": "mes",
                        "metricas": datos_estructurados
                    }
                })

            texto = responder_comparacion_consistente(
                cliente_id,
                "mes"
            )

            if not isinstance(texto, str) or not texto.strip():
                return error_seguro("respuesta_invalida")

            return serializar({
                "ok": True,
                "herramienta": nombre,
                "datos": {
                    "periodo": "mes",
                    "metrica": "comparacion_general",
                    "texto": texto
                }
            })

        # --------------------------------
        # BORRADOR DE RECLAMO
        # --------------------------------
        if nombre in (
            "preparar_borrador_reclamo",
            "consultar_borrador_reclamo"
        ):

            if nombre == "preparar_borrador_reclamo":

                # No crear un borrador paralelo
                # al formulario ni al chat local.
                if (
                    contexto.get("borrador_interfaz") is not None
                    or contexto.get("flujo_reclamo") is not None
                    or contexto.get("v2_tool_borrador") is not None
                ):
                    return error_seguro(
                        "solicitud_ya_activa"
                    )

                if set(datos) != {
                    "tipo",
                    "descripcion",
                    "ubicacion"
                }:
                    return error_seguro(
                        "argumentos_invalidos"
                    )

            salida = ejecutar_herramienta_reclamo(
                nombre=nombre,
                argumentos=serializar(datos),
                contexto=contexto
            )

            if isinstance(salida, str):
                respuesta = json.loads(salida)
            else:
                respuesta = salida

            if not isinstance(respuesta, dict):
                return error_seguro("respuesta_invalida")

            # Solo exponemos campos aprobados.
            # El token permanece en el backend.
            campos_publicos = (
                "preparado",
                "tipo",
                "descripcion",
                "ubicacion",
                "estado",
                "mensaje",
                "error"
            )

            datos_publicos = {
                clave: respuesta[clave]
                for clave in campos_publicos
                if clave in respuesta
            }

            return serializar({
                "ok": "error" not in datos_publicos,
                "herramienta": nombre,
                "datos": datos_publicos
            })

    except Exception as error:

        # Registrar solo el tipo del error,
        # sin mensajes ni datos de clientes.
        logger.error(
            "Fallo de herramienta %s: %s",
            nombre,
            type(error).__name__
        )

        return error_seguro("ejecucion_fallida")

    return error_seguro("herramienta_no_autorizada")
