
import json
import streamlit as st

from modules.ai_tools_v2 import (
    ejecutar_herramienta_adicional
)
from modules.variation_analysis import (
    responder_comparacion_consistente
)


st.set_page_config(
    page_title="AquaIA v2 - Modo local",
    page_icon="💧"
)

# Solo datos ficticios.
# NO es un inicio de sesión real.
CLIENTE_DEMO_ID = 3


def iniciar_contexto():
    if "v2_mensajes" not in st.session_state:
        st.session_state.v2_mensajes = [
            {
                "role": "assistant",
                "content": (
                    "¡Hola! Soy AquaIA v2. 💧\n\n"
                    "Estamos utilizando un modo de "
                    "prueba local sin costos de API. "
                    "Puedes consultar facturación, "
                    "consumos y solicitudes ficticias."
                )
            }
        ]

    if "v2_contexto" not in st.session_state:
        st.session_state.v2_contexto = {
            "ultimo_tema": None,
            "solicitud_consultada": None
        }


def guardar_mensaje(rol, contenido):
    st.session_state.v2_mensajes.append({
        "role": rol,
        "content": contenido
    })


def realizar_consulta(tema):
    """
    Ejecuta herramientas de lectura directamente
    en Python, sin llamar a OpenAI.
    """

    st.session_state.v2_contexto["ultimo_tema"] = tema

    try:
        if tema == "facturacion":

            salida = ejecutar_herramienta_adicional(
                nombre="consultar_deuda",
                argumentos="{}",
                cliente_id=CLIENTE_DEMO_ID
            )

            datos = json.loads(salida)

            if "error" in datos:
                return "No pude consultar la deuda."

            monto = datos["monto_pendiente_clp"]

            return (
                "💧 **Facturación de prueba**\n\n"
                f"Monto pendiente registrado: "
                f"**${monto:,.0f} CLP**\n\n"
                "Esta información corresponde "
                "exclusivamente a datos ficticios."
            )

        if tema == "solicitudes":

            salida = ejecutar_herramienta_adicional(
                nombre="consultar_ultimo_reclamo",
                argumentos="{}",
                cliente_id=CLIENTE_DEMO_ID
            )

            datos = json.loads(salida)

            if "error" in datos:
                return "No pude consultar las solicitudes."

            if not datos["encontrada"]:
                return (
                    "No encontré solicitudes "
                    "para este cliente de prueba."
                )

            st.session_state.v2_contexto[
                "solicitud_consultada"
            ] = datos["numero"]

            return (
                "💧 **Última solicitud registrada**\n\n"
                f"**Número:** #{datos['numero']}\n\n"
                f"**Tipo:** {datos['tipo']}\n\n"
                f"**Estado:** {datos['estado']}\n\n"
                f"{datos['explicacion_estado']}\n\n"
                "No tengo una fecha de resolución "
                "confirmada."
            )

        if tema == "consumo":

            return responder_comparacion_consistente(
                CLIENTE_DEMO_ID,
                "mes"
            )

        return (
            "Selecciona facturación, consumos "
            "o solicitudes para continuar."
        )

    except Exception:
        # No mostramos mensajes internos ni datos
        # de SQLite al usuario.
        return (
            "Tuve un inconveniente al consultar "
            "los datos ficticios. "
            "Intenta nuevamente."
        )


def consultar_y_guardar(tema, pregunta):
    guardar_mensaje("user", pregunta)
    respuesta = realizar_consulta(tema)
    guardar_mensaje("assistant", respuesta)


iniciar_contexto()

st.title("💧 AquaIA Conversacional v2")

st.caption(
    "Modo local | Cliente Demo 03 | "
    "Datos ficticios | Sin consumo de créditos API"
)

with st.sidebar:
    st.subheader("Pruebas de AquaIA")

    st.info(
        "Esta pantalla usa un cliente ficticio "
        "fijo. No representa autenticación real."
    )

    if st.button("Nueva conversación"):
        st.session_state.pop("v2_mensajes", None)
        st.session_state.pop("v2_contexto", None)
        st.rerun()

st.subheader("¿Qué deseas consultar?")

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("💳 Facturación"):
        consultar_y_guardar(
            "facturacion",
            "¿Cuánto debo?"
        )

with col2:
    if st.button("📋 Reclamos"):
        consultar_y_guardar(
            "solicitudes",
            "¿Cómo va mi último reclamo?"
        )

with col3:
    if st.button("📊 Consumo"):
        consultar_y_guardar(
            "consumo",
            "¿Cómo cambió mi consumo mensual?"
        )

st.divider()

for mensaje in st.session_state.v2_mensajes:
    with st.chat_message(mensaje["role"]):
        st.markdown(mensaje["content"])

pregunta = st.chat_input(
    "Escribe un mensaje..."
)

if pregunta is not None and pregunta.strip():

    guardar_mensaje("user", pregunta)

    # Respuesta local deliberadamente limitada:
    # todavía NO utiliza el modelo de IA.
    respuesta = (
        "Recibí tu mensaje. 💧\n\n"
        "En este modo sin API puedo realizar "
        "consultas mediante los botones de arriba. "
        "Cuando conectemos nuevamente el modelo, "
        "podré interpretar preguntas libres "
        "y continuar la conversación."
    )

    guardar_mensaje("assistant", respuesta)
    st.rerun()
