
import json
import unicodedata

from modules.ai_tools_v2 import (
    ejecutar_herramienta_adicional
)
from modules.variation_analysis import (
    responder_comparacion_consistente,
    responder_variacion
)
from modules.local_complaint_flow_v2 import (
    procesar_reclamo_local
)
from modules.session_security_v2 import (
    validar_cliente_sesion,
    ErrorSeguridadSesion
)


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD", texto.lower().strip()
    )
    return "".join(
        letra for letra in texto
        if unicodedata.category(letra) != "Mn"
    )


def ejecutar_consulta(nombre, cliente_id):
    """
    Ejecuta únicamente herramientas
    autorizadas de solo lectura.
    """
    salida = ejecutar_herramienta_adicional(
        nombre=nombre,
        argumentos="{}",
        cliente_id=cliente_id
    )

    if salida is None:
        return {"error": "Herramienta no disponible"}

    return json.loads(salida)


def procesar_conversacion_local(
    mensaje,
    cliente_id,
    contexto,
    borrador_interfaz=None
):
    """
    Punto único de entrada conversacional v2.

    Este motor NO usa OpenAI.
    Conserva el contexto en un diccionario
    proporcionado por Streamlit.
    """

    if not isinstance(mensaje, str) or not mensaje.strip():
        return "Escríbeme qué necesitas consultar. 💧"

    if len(mensaje) > 2000:
        return "¿Puedes resumir tu consulta?"

    # Comprobar que la conversación está
    # vinculada al mismo cliente ficticio.
    try:
        validar_cliente_sesion(
            contexto,
            cliente_id
        )
    except ErrorSeguridadSesion:
        return (
            "No puedo verificar la sesión de "
            "este cliente. Inicia una sesión "
            "de prueba válida."
        )

    pregunta = normalizar(mensaje)

    # 1. Reclamos en curso y nuevos registros.
    # El módulo existente mantiene confirmación,
    # idempotencia y verificación del guardado.
    respuesta_reclamo = procesar_reclamo_local(
        mensaje=mensaje,
        contexto=contexto,
        cliente_id=cliente_id,
        borrador_interfaz=borrador_interfaz
    )

    if respuesta_reclamo is not None:
        contexto["ultimo_tema"] = "solicitudes"
        return respuesta_reclamo

    # 2. Aclaraciones sobre una comparación.
    pregunta_explicativa = any(
        expresion in pregunta
        for expresion in (
            "por que cambio",
            "por que aumento",
            "por que disminuyo",
            "por que bajo",
            "a que se debe",
            "explicame el cambio"
        )
    )

    cuestiona_respuesta = any(
        expresion in pregunta
        for expresion in (
            "te contradices",
            "me dijiste que",
            "antes dijiste",
            "no te estas contradiciendo"
        )
    )

    comparacion_previa = contexto.get(
        "ultima_comparacion_consumo"
    )

    if pregunta_explicativa or cuestiona_respuesta:

        if (
            contexto.get("ultimo_tema") == "consumo"
            and comparacion_previa is not None
        ):
            # Volvemos a consultar los cálculos.
            # No inventamos una causa ni cifras.
            explicacion = responder_variacion(
                cliente_id,
                "mes"
            )

            if cuestiona_respuesta:
                return (
                    "Gracias por señalar la diferencia. "
                    "Revisemos las métricas: el total "
                    "mensual y el promedio diario "
                    "pueden cambiar en direcciones "
                    "distintas.\n\n"
                    + explicacion
                )

            return explicacion

        return (
            "Para explicarte correctamente un "
            "cambio, primero necesitamos consultar "
            "la comparación mensual de consumo."
        )

    # 3. Facturación.
    if any(p in pregunta for p in (
        "factura",
        "boleta",
        "cuanto debo",
        "mi deuda",
        "deuda pendiente"
    )):

        datos = ejecutar_consulta(
            "consultar_deuda",
            cliente_id
        )

        if "error" in datos:
            return "No pude verificar la deuda. 💧"

        contexto["ultimo_tema"] = "facturacion"

        monto = datos["monto_pendiente_clp"]
        monto_clp = f"{monto:,.0f}".replace(",", ".")

        return (
            "💧 Revisé tu facturación de prueba.\n\n"
            f"El monto pendiente registrado es "
            f"**${monto_clp} CLP**.\n\n"
            "Es información ficticia y no confirma "
            "que se haya realizado algún pago."
        )

    # 4. Consultas de consumo.
    if any(p in pregunta for p in (
        "consumo",
        "consumi",
        "litros",
        "comparacion mensual"
    )):

        comparacion = responder_comparacion_consistente(
            cliente_id,
            "mes"
        )

        contexto["ultimo_tema"] = "consumo"

        # Guardamos referencia a la consulta,
        # no inventamos ni alteramos las cifras.
        contexto["ultima_comparacion_consumo"] = {
            "tipo": "mes"
        }

        return comparacion

    # 5. Seguimiento de reclamos.
    if any(p in pregunta for p in (
        "mi reclamo",
        "mi solicitud",
        "ultimo reclamo",
        "ultima solicitud",
        "estado del reclamo"
    )):

        datos = ejecutar_consulta(
            "consultar_ultimo_reclamo",
            cliente_id
        )

        if "error" in datos:
            return (
                "No pude consultar el estado "
                "de las solicitudes. 💧"
            )

        contexto["ultimo_tema"] = "solicitudes"

        if not datos["encontrada"]:
            return (
                "No encontré solicitudes "
                "registradas para este cliente "
                "ficticio."
            )

        contexto["solicitud_consultada"] = (
            datos["numero"]
        )

        return (
            "💧 Revisé tu último reclamo.\n\n"
            f"**Número:** #{datos['numero']}\n\n"
            f"**Tipo:** {datos['tipo']}\n\n"
            f"**Estado:** {datos['estado']}\n\n"
            f"{datos['explicacion_estado']}\n\n"
            "No tengo una fecha de resolución "
            "confirmada."
        )

    # 6. Saludo y mensajes no reconocidos.
    if pregunta in (
        "hola",
        "buenas",
        "buenos dias",
        "hola aquaia"
    ):
        return (
            "¡Hola! 💧 Estoy aquí para ayudarte "
            "con facturación, consumos y reclamos "
            "de prueba. ¿Qué necesitas?"
        )

    return (
        "Quiero ayudarte, pero en este modo "
        "local todavía no interpreto todas "
        "las preguntas libres. 💧\n\n"
        "Puedes preguntarme por tu deuda, "
        "tu consumo mensual o tu último reclamo. "
        "También puedes decir "
        "**quiero registrar un reclamo**."
    )
