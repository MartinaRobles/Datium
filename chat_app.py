
import traceback
import streamlit as st
from modules.conversation_service import (
    procesar_conversacion
)
import logging
from modules.customers import listar_clientes
from modules.session_manager import (
    inicializar_sesion,
    iniciar_sesion,
    cerrar_sesion,
    cliente_autenticado
)

logging.basicConfig(
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("AquaIA")


st.set_page_config(
    page_title="AquaIA - Chat",
    page_icon="💧",
    layout="centered"
)

inicializar_sesion()

st.title("💧 AquaIA")
st.caption("Asistente personalizado - Prototipo con datos ficticios")


# ----------------------------------------
# INICIO DE SESIÓN DE DEMOSTRACIÓN
# ----------------------------------------

if not cliente_autenticado():

    st.subheader("Iniciar sesión de prueba")

    clientes = listar_clientes()

    if not clientes:
        st.error("No existen clientes de prueba.")
        st.stop()

    opciones = {
        cliente["id"]: cliente
        for cliente in clientes
    }

    cliente_id = st.selectbox(
        "Selecciona un cliente ficticio",
        options=list(opciones.keys()),
        format_func=lambda id: opciones[id]["nombre"]
    )

    st.warning(
        "Este acceso es solamente para desarrollo local. "
        "Todavía no está integrado con el OTP."
    )

    if st.button("Iniciar sesión", type="primary"):

        iniciar_sesion(opciones[cliente_id])
        st.rerun()

    st.stop()


# ----------------------------------------
# SESIÓN ACTIVA
# ----------------------------------------

st.sidebar.success(
    f"Sesión: {st.session_state.nombre_cliente}"
)

if st.sidebar.button("Cerrar sesión"):

    cerrar_sesion()
    st.rerun()


st.subheader(
    f"Hola, {st.session_state.nombre_cliente}"
)

st.write("Puedes comenzar a conversar conmigo.")


# ----------------------------------------
# HISTORIAL DE CONVERSACIÓN
# ----------------------------------------

for mensaje in st.session_state.mensajes:

    with st.chat_message(mensaje["role"]):
        st.write(mensaje["content"])



# ----------------------------------------
# ENTRADA DEL CLIENTE
# ----------------------------------------

pregunta = st.chat_input(
    "Escribe tu pregunta..."
)

# Solo procesamos mensajes que realmente
# fueron enviados por el cliente.
if pregunta is not None and pregunta.strip():

    # Guardar mensaje del cliente.
    st.session_state.mensajes.append({
        "role": "user",
        "content": pregunta
    })

    with st.chat_message("user"):
        st.write(pregunta)

    # Procesar mediante AquaIA.
    try:
        
        respuesta = procesar_conversacion(
            mensaje=pregunta,
        cliente_id=st.session_state.cliente_id,
        estado_solicitud=st.session_state.solicitud_pendiente,
        contexto=st.session_state.contexto_ia
        )


    except Exception as error:

        # Diagnóstico temporal del prototipo.
        import traceback

        print(
            "Error de AquaIA:",
            type(error).__name__
        )

        traceback.print_exc()

        respuesta = (
            "Disculpa, tuve un inconveniente técnico. "
            "💧 No quiero entregarte información "
            "incorrecta. Inténtalo nuevamente."
        )

    # Guardar respuesta del asistente.
    st.session_state.mensajes.append({
        "role": "assistant",
        "content": respuesta
    })

    # Mostrar respuesta.
    with st.chat_message("assistant"):
        st.markdown(respuesta)
