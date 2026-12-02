
import streamlit as st

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)


st.set_page_config(
    page_title="AquaIA - Demostracion",
    page_icon="💧",
    layout="wide"
)

CLIENTE_DEMO_ID = 3


def crear_motor():
    """
    Crea un motor exclusivo de esta demo.

    No utiliza OpenAI ni SQLite.
    """
    return MotorMulticanalSimulado(
        cliente_id=CLIENTE_DEMO_ID,
        consumption_provider=proveedor_consumo_demo,
        read_provider=ejecutar_lectura_demo
    )


def iniciar_demo():

    if "demo_motor" not in st.session_state:
        st.session_state.demo_motor = crear_motor()

    if "demo_mensajes" not in st.session_state:
        st.session_state.demo_mensajes = [{
            "role": "assistant",
            "content": (
                "¡Hola! Soy AquaIA. 💧\n\n"
                "Esta es una demostración con datos "
                "completamente ficticios.\n\n"
                "Puedes consultarme tu deuda, "
                "consumo mensual o último reclamo."
            )
        }]


def borrador_demo_activo():

    borrador = st.session_state.demo_motor.contexto.get(
        "v2_tool_borrador"
    )

    return (
        isinstance(borrador, dict)
        and borrador.get("estado") == (
            "pendiente_confirmacion"
        )
    )


def reiniciar_demo():

    # No descartamos silenciosamente un
    # borrador pendiente.
    if borrador_demo_activo():
        st.warning(
            "Tienes un borrador de prueba pendiente. "
            "Descártalo explícitamente antes "
            "de iniciar una nueva conversación."
        )
        return

    st.session_state.demo_motor = crear_motor()

    st.session_state.demo_mensajes = [{
        "role": "assistant",
        "content": (
            "¡Hola! Iniciamos una nueva "
            "conversación ficticia. 💧"
        )
    }]

    st.rerun()


def enviar_mensaje(texto):

    if not isinstance(texto, str) or not texto.strip():
        return

    motor = st.session_state.demo_motor

    st.session_state.demo_mensajes.append({
        "role": "user",
        "content": texto
    })

    try:
        respuesta = motor.procesar(texto)

    except Exception:
        respuesta = (
            "Tuve un inconveniente al procesar "
            "la consulta de demostración. "
            "No se realizó ningún registro."
        )

    st.session_state.demo_mensajes.append({
        "role": "assistant",
        "content": respuesta
    })

    st.rerun()


iniciar_demo()

motor = st.session_state.demo_motor

st.title("💧 AquaIA")
st.caption(
    "Demostración conversacional | "
    "Datos sintéticos | OpenAI desactivado"
)

with st.sidebar:

    st.subheader("Panel de demostración")

    st.info(
        "Cliente Demo 03. "
        "Identidad fija de pruebas, "
        "sin autenticación real."
    )

    st.write("**Estado de la sesión**")
    st.write(
        "Turnos:",
        motor.contexto.get("numero_turno", 0)
    )
    st.write(
        "Último tema:",
        motor.contexto.get("ultimo_tema")
        or "Sin consultas"
    )

    if st.button(
        "Nueva conversación",
        use_container_width=True
    ):
        reiniciar_demo()

    st.divider()

    st.write("**Actividad de herramientas**")
    st.caption(
        "Solo nombres autorizados y estados. "
        "No se muestran tokens, argumentos "
        "ni resultados privados."
    )

    eventos = motor.eventos_herramientas

    if not eventos:
        st.write("Aún no se han utilizado herramientas.")

    for evento in reversed(eventos):
        correcto = evento["resultado"] == "correcto"

        simbolo = "✅" if correcto else "⚠️"

        st.write(
            simbolo,
            evento["herramienta"],
            "—",
            evento["resultado"]
        )


st.subheader("Consultas de ejemplo")

col1, col2, col3 = st.columns(3)

with col1:
    if st.button(
        "💳 ¿Cuánto debo?",
        use_container_width=True
    ):
        enviar_mensaje("¿Cuánto debo?")

with col2:
    if st.button(
        "📊 Consumo mensual",
        use_container_width=True
    ):
        enviar_mensaje(
            "¿Cómo cambió mi consumo mensual?"
        )

with col3:
    if st.button(
        "📋 Último reclamo",
        use_container_width=True
    ):
        enviar_mensaje(
            "¿Cómo va mi último reclamo?"
        )


st.divider()

for mensaje in st.session_state.demo_mensajes:

    with st.chat_message(mensaje["role"]):

        if mensaje["role"] == "user":
            st.write(mensaje["content"])
        else:
            st.markdown(mensaje["content"])


borrador = motor.contexto.get(
    "v2_tool_borrador"
)

if borrador_demo_activo():

    st.divider()
    st.subheader("Borrador ficticio preparado")

    st.write("Tipo:", borrador["tipo"])
    st.write("Descripción:", borrador["descripcion"])
    st.write("Ubicación:", borrador["ubicacion"])

    st.info(
        "El borrador no está registrado. "
        "Esta demostración no permite "
        "confirmar ni guardar solicitudes."
    )

    if st.button("Descartar borrador de prueba"):

        # Solo descartamos la preparación
        # local; no escribimos en SQLite.
        motor.contexto["v2_tool_borrador"] = None

        st.rerun()


pregunta = st.chat_input(
    "Escribe tu consulta para AquaIA..."
)

if pregunta:
    enviar_mensaje(pregunta)
