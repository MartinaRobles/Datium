
from modules.draft_manager_v2 import (
    preparar_borrador_compartido
)
from modules.fake_model_v2 import ModeloSimulado

from modules.tool_cycle_v2 import (
    CoordinadorHerramientas
)

from modules.draft_handoff_v2 import (
    transferir_borrador_herramienta
)
from modules.local_complaint_flow_v2 import (
    procesar_reclamo_local
)
from modules.secure_complaints_v2 import (
    guardar_solicitud_segura
)
from modules.complaint_draft_v2 import (
    TIPOS_PERMITIDOS,
    crear_borrador,
    confirmar_borrador,
    cancelar_borrador
)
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
    if "v2_borrador" not in st.session_state:
        st.session_state.v2_borrador = None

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
            "solicitud_consultada": None,
            "flujo_reclamo": None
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

    flujo = st.session_state.v2_contexto.get(
        "flujo_reclamo"
    )

    borrador = st.session_state.v2_borrador

    # No perder un token de una operación
    # cuyo resultado todavía es incierto.
    operacion_pendiente = (
        isinstance(flujo, dict)
        and flujo.get("etapa") == "guardado_pendiente"
    )

    # Advertir si hay un borrador del formulario
    # que todavía no terminó su proceso.
    borrador_pendiente = (
        isinstance(borrador, dict)
        and borrador.get("estado") in (
            "pendiente_confirmacion",
            "confirmado_sin_guardar"
        )
    )

    if operacion_pendiente:

        st.warning(
            "Hay un registro cuyo resultado "
            "todavía debemos verificar. 💧\n\n"
            "Escribe 'verificar registro' "
            "en el chat antes de iniciar "
            "otra conversación."
        )

    elif borrador_pendiente:

        st.warning(
            "Tienes un borrador sin terminar. "
            "Confírmalo, guárdalo o cancélalo "
            "desde el formulario antes de "
            "iniciar otra conversación."
        )

    else:

        st.session_state.pop(
            "v2_mensajes", None
        )

        st.session_state.pop(
            "v2_contexto", None
        )

        st.session_state.pop(
            "v2_borrador", None
        )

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


# ----------------------------------------
# SOLICITUDES V2 - BORRADOR LOCAL
# ----------------------------------------

st.subheader("Registrar un problema")


# ----------------------------------------
# DEMOSTRACIÓN DE FUNCTION CALLING
# ----------------------------------------

st.caption(
    "Simulación de herramientas sin OpenAI."
)

if st.button(
    "Simular preparación con IA",
    key="simular_reclamo_v2"
):

    flujo = st.session_state.v2_contexto.get(
        "flujo_reclamo"
    )

    if st.session_state.v2_borrador is not None:
        st.warning(
            "Ya tienes un borrador en la interfaz. "
            "Termina ese proceso antes de simular otro."
        )

    elif flujo is not None:
        st.warning(
            "Hay un registro conversacional "
            "en curso. Termínalo antes de continuar."
        )

    else:
        try:
            # No utiliza OpenAI.
            modelo = ModeloSimulado()

            coordinador = CoordinadorHerramientas(
                modelo=modelo
            )

            respuesta = coordinador.procesar(
                "Quiero preparar un reclamo "
                "por baja presión de agua."
            )

            borrador_preparado = (
                transferir_borrador_herramienta(
                    contexto_herramientas=(
                        coordinador.contexto
                    ),
                    borrador_interfaz=(
                        st.session_state.v2_borrador
                    ),
                    flujo_conversacional=flujo
                )
            )

            # La interfaz se convierte en la
            # única responsable del borrador.
            st.session_state.v2_borrador = (
                borrador_preparado
            )

            st.rerun()

        except (ValueError, TypeError):
            st.error(
                "No pude preparar el borrador "
                "de demostración."
            )

borrador = st.session_state.v2_borrador

if borrador is None:

    with st.form("formulario_reclamo_v2"):

        tipo = st.selectbox(
            "Tipo de problema",
            TIPOS_PERMITIDOS
        )

        descripcion = st.text_area(
            "Describe el problema",
            max_chars=1000
        )

        ubicacion = st.text_input(
            "Ubicación del problema",
            max_chars=200
        )

        preparar = st.form_submit_button(
            "Revisar solicitud"
        )

    if preparar:
        try:
            
            st.session_state.v2_borrador = preparar_borrador_compartido(
                tipo=tipo,
                descripcion=descripcion,
                ubicacion=ubicacion,
                borrador_actual=st.session_state.v2_borrador,
                flujo_actual=st.session_state.v2_contexto.get(
                    "flujo_reclamo"
                )
            )

            st.rerun()

        except ValueError as error:
            st.warning(str(error))

elif borrador["estado"] == "pendiente_confirmacion":

    st.write("**Revisa los datos antes de confirmar:**")
    st.write("Tipo:", borrador["tipo"])
    st.write("Descripción:", borrador["descripcion"])
    st.write("Ubicación:", borrador["ubicacion"])

    col_confirmar, col_editar, col_cancelar = st.columns(3)

    with col_confirmar:
        if st.button("Confirmar solicitud"):
            confirmar_borrador(borrador)
            st.rerun()

    with col_editar:
        if st.button("Editar"):
            st.session_state.v2_borrador = None
            st.rerun()

    with col_cancelar:
        if st.button("Cancelar solicitud"):
            cancelar_borrador(borrador)
            st.rerun()


elif borrador["estado"] == "confirmado_sin_guardar":

    st.success(
        "Confirmaste los datos del borrador. 💧"
    )

    st.write(
        "La solicitud todavía no está registrada."
    )

    st.write(
        "Presiona el botón para guardarla "
        "en la base de datos ficticia."
    )

    if st.button(
        "Guardar solicitud",
        type="primary"
    ):
        try:
            resultado = guardar_solicitud_segura(
                cliente_id=CLIENTE_DEMO_ID,
                borrador=borrador
            )

            numero = resultado["solicitud_id"]

            guardar_mensaje(
                "assistant",
                (
                    "💧 Tu solicitud de prueba "
                    f"fue registrada con el número "
                    f"**#{numero}**.\n\n"
                    "Puedes consultar su estado "
                    "desde AquaIA."
                )
            )

            st.rerun()

        except Exception as error:
            import logging

            logging.getLogger("AquaIA.v2").error(
                "Registro de solicitud fallido: %s",
                type(error).__name__
            )

            st.error(
                "No pude registrar la solicitud. "
                "No se confirmó un nuevo registro. "
                "Puedes intentar nuevamente."
            )

elif borrador["estado"] == "registrado":

    st.success(
        "Solicitud registrada correctamente. 💧"
    )

    st.write(
        "Número de solicitud:",
        f"#{borrador['solicitud_id']}"
    )

    st.caption(
        "Datos ficticios del prototipo AquaIA."
    )

    if st.button("Registrar otra solicitud"):
        st.session_state.v2_borrador = None
        st.rerun()


elif borrador["estado"] == "cancelado":

    st.info(
        "Cancelaste el borrador. "
        "No se registró ninguna solicitud."
    )

    if st.button("Crear otro borrador"):
        st.session_state.v2_borrador = None
        st.rerun()


for mensaje in st.session_state.v2_mensajes:
    with st.chat_message(mensaje["role"]):
        st.markdown(mensaje["content"])


pregunta = st.chat_input(
    "Escribe un mensaje..."
)

if pregunta is not None and pregunta.strip():

    guardar_mensaje("user", pregunta)

    
    respuesta = procesar_reclamo_local(
        mensaje=pregunta,
        contexto=st.session_state.v2_contexto,
        cliente_id=CLIENTE_DEMO_ID,
        borrador_interfaz=st.session_state.v2_borrador
    )


    # Si no estamos registrando un reclamo,
    # conservamos el comportamiento local anterior.
    if respuesta is None:
        respuesta = (
            "Recibí tu mensaje. 💧\n\n"
            "En este modo sin API puedes usar "
            "los botones para consultar facturación, "
            "consumos y solicitudes.\n\n"
            "También puedes escribir "
            "**quiero registrar un reclamo** "
            "para iniciar un registro guiado."
        )

    guardar_mensaje("assistant", respuesta)

    st.rerun()
