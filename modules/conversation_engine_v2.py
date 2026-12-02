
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
from modules.conversation_memory_v2 import (
    registrar_foco_consumo,
    interpretar_seguimiento_consumo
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
   
    # 2. Memoria y seguimientos de consumo.
    seguimiento = interpretar_seguimiento_consumo(
        mensaje,
        contexto
    )

    if seguimiento in (
        "promedio_diario",
        "total_mensual"
    ):
        comparacion = responder_comparacion_consistente(
            cliente_id,
            "mes"
        )

        registrar_foco_consumo(
            contexto,
            periodo="mes",
            metrica=seguimiento
        )

        if seguimiento == "promedio_diario":
            introduccion = (
                "💧 Seguimos hablando del consumo "
                "mensual. Revisemos especialmente "
                "el **promedio diario**.\n\n"
            )
        else:
            introduccion = (
                "💧 Seguimos hablando del consumo "
                "mensual. Revisemos especialmente "
                "el **total del mes**.\n\n"
            )

        return introduccion + comparacion

    if seguimiento in (
        "explicacion",
        "contradiccion"
    ):
        explicacion = responder_variacion(
            cliente_id,
            "mes"
        )

        memoria = contexto[
            "ultima_comparacion_consumo"
        ]

        metrica = memoria.get(
            "metrica",
            "comparacion_general"
        )

        if seguimiento == "contradiccion":
            introduccion = (
                "Revisemos la posible contradicción. "
                "El consumo total mensual y el "
                "promedio diario son métricas "
                "diferentes y pueden mostrar "
                "tendencias distintas.\n\n"
            )

        elif metrica == "promedio_diario":
            introduccion = (
                "💧 Seguimos hablando del "
                "**promedio diario**.\n\n"
            )

        elif metrica == "total_mensual":
            introduccion = (
                "💧 Seguimos hablando del "
                "**consumo total mensual**.\n\n"
            )

        else:
            introduccion = (
                "💧 Revisemos la comparación "
                "mensual anterior.\n\n"
            )

        return (
            introduccion
            + explicacion
            + "\n\nEstas variaciones no permiten "
            "establecer por sí solas una causa "
            "específica."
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
       
        registrar_foco_consumo(
            contexto,
            periodo="mes",
            metrica="comparacion_general"
        )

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
