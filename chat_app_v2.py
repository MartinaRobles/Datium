
import json
import logging

import streamlit as st

from modules.operation_recovery_v2 import (
    recuperar_estado_operacion
)
from modules.session_security_v2 import (
    validar_cliente_sesion,
    ErrorSeguridadSesion
)
from modules.ai_tools_v2 import (
    ejecutar_herramienta_adicional
)
from modules.variation_analysis import (
    responder_comparacion_consistente
)
from modules.complaint_draft_v2 import (
    TIPOS_PERMITIDOS,
    confirmar_borrador,
    cancelar_borrador
)
from modules.secure_complaints_v2 import (
    guardar_solicitud_segura,
    consultar_operacion
)
from modules.local_complaint_flow_v2 import (
    procesar_reclamo_local
)
from modules.draft_manager_v2 import (
    preparar_borrador_compartido
)
from modules.request_session_v2 import (
    inicializar_estado_registro
)
from modules.request_state_v2 import (
    obtener_estado_solicitud
)
from modules.fake_model_v2 import ModeloSimulado
from modules.tool_cycle_v2 import CoordinadorHerramientas
from modules.draft_handoff_v2 import (
    transferir_borrador_herramienta
)


# ========================================
# CONFIGURACIÓN
# ========================================

st.set_page_config(
    page_title="AquaIA v2 - Modo local",
    page_icon="💧"
)

logger = logging.getLogger("AquaIA.v2")

# Únicamente para pruebas ficticias.
# No representa autenticación real.
CLIENTE_DEMO_ID = 3


# ========================================
# SESIÓN Y MEMORIA
# ========================================

def iniciar_contexto():

    if "v2_mensajes" not in st.session_state:
        st.session_state.v2_mensajes = [
            {
                "role": "assistant",
                "content": (
                    "¡Hola! Soy AquaIA v2. 💧\n\n"
                    "Estoy funcionando en modo local, "
                    "sin llamadas a OpenAI.\n\n"
                    "Puedes consultar facturas, "
                    "consumos o solicitudes ficticias "
                    "y registrar reclamos de prueba."
                )
            }
        ]

    if "v2_contexto" not in st.session_state:
        st.session_state.v2_contexto = {
            "ultimo_tema": None,
            "solicitud_consultada": None,
            "flujo_reclamo": None,
            "borrador_interfaz": None
        }

    # Compatibilidad con sesiones anteriores.
    # No volvemos a crear la clave antigua.
    borrador_anterior = st.session_state.get(
        "v2_borrador"
    )

    inicializar_estado_registro(
        contexto=st.session_state.v2_contexto,
        borrador_anterior=borrador_anterior
    )

    # Se elimina solamente tras migrar.
    st.session_state.pop("v2_borrador", None)


def guardar_mensaje(rol, contenido):
    st.session_state.v2_mensajes.append({
        "role": rol,
        "content": contenido
    })


def contexto_actual():
    return st.session_state.v2_contexto


def borrador_actual():
    return contexto_actual()["borrador_interfaz"]


# ========================================
# CONSULTAS DE SOLO LECTURA
# ========================================

def realizar_consulta(tema):

    try:
        if tema == "facturacion":

            salida = ejecutar_herramienta_adicional(
                nombre="consultar_deuda",
                argumentos="{}",
                cliente_id=CLIENTE_DEMO_ID
            )

            datos = json.loads(salida)

            if "error" in datos:
                return "No pude verificar tu deuda."

            monto = datos["monto_pendiente_clp"]

            return (
                "💧 **Facturación ficticia**\n\n"
                f"Monto pendiente registrado: "
                f"**${monto:,.0f} CLP**\n\n"
                "Esta información pertenece "
                "a nuestra base de pruebas."
            )

        if tema == "solicitudes":

            salida = ejecutar_herramienta_adicional(
                nombre="consultar_ultimo_reclamo",
                argumentos="{}",
                cliente_id=CLIENTE_DEMO_ID
            )

            datos = json.loads(salida)

            if "error" in datos:
                return (
                    "No pude verificar las solicitudes."
                )

            if not datos["encontrada"]:
                return (
                    "No encontré solicitudes "
                    "para este cliente ficticio."
                )

            contexto_actual()[
                "solicitud_consultada"
            ] = datos["numero"]

            return (
                "💧 **Última solicitud**\n\n"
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

        return "Selecciona un tema de consulta."

    except Exception as error:

        logger.error(
            "Error de consulta: %s",
            type(error).__name__
        )

        return (
            "No pude verificar los datos "
            "en este momento. 💧"
        )


def consultar_y_guardar(tema, pregunta):

    guardar_mensaje("user", pregunta)

    respuesta = realizar_consulta(tema)

    contexto_actual()["ultimo_tema"] = tema

    guardar_mensaje("assistant", respuesta)


# ========================================
# REGISTRO SEGURO DEL FORMULARIO
# ========================================

def guardar_borrador_formulario(borrador):

    try:
        resultado = guardar_solicitud_segura(
            cliente_id=CLIENTE_DEMO_ID,
            borrador=borrador
        )

        numero = resultado["solicitud_id"]

    except Exception as error:

        logger.error(
            "Error de registro: %s",
            type(error).__name__
        )

        # Puede existir un registro confirmado
        # aunque falle la respuesta de la app.
        try:
            operacion = consultar_operacion(
                CLIENTE_DEMO_ID,
                borrador["token"]
            )

        except Exception as verificacion_error:

            logger.error(
                "Error de verificación: %s",
                type(verificacion_error).__name__
            )

            st.error(
                "No pude verificar si la solicitud "
                "se registró. Conservaremos el "
                "borrador y su token para reintentar."
            )
            return

        if operacion is None:

            st.warning(
                "No aparece un registro confirmado "
                "para esta operación. Puedes "
                "reintentar con el mismo borrador."
            )
            return

        numero = operacion["solicitud_id"]

        borrador["estado"] = "registrado"
        borrador["solicitud_id"] = numero

    # Tanto un guardado nuevo como uno recuperado
    # utilizan el número real de SQLite.
    contexto_actual()["ultimo_tema"] = "solicitudes"
    contexto_actual()["solicitud_consultada"] = numero

    guardar_mensaje(
        "assistant",
        (
            "💧 **Solicitud registrada.**\n\n"
            f"Tu número es **#{numero}**.\n\n"
            "Este registro contiene datos ficticios."
        )
    )

    st.rerun()


# ========================================
# CONTROL DE NUEVA CONVERSACIÓN
# ========================================

def reiniciar_conversacion():

    estado = obtener_estado_solicitud(
        borrador_interfaz=borrador_actual(),
        flujo_chat=contexto_actual().get(
            "flujo_reclamo"
        )
    )

    if not estado["puede_reiniciar"]:

        if estado["estado"] == "guardado_pendiente":
            st.warning(
                "Existe un registro pendiente "
                "de verificación. Escribe "
                "'verificar registro' en el chat."
            )

        elif estado["estado"] == "conflicto":
            st.error(
                "Se detectaron dos procesos activos. "
                "No se borrará la información."
            )

        else:
            st.warning(
                "Hay una solicitud en preparación. "
                "Termínala o cancélala antes "
                "de reiniciar la conversación."
            )

        return

    st.session_state.pop("v2_mensajes", None)
    st.session_state.pop("v2_contexto", None)

    st.rerun()


# ========================================
# HERRAMIENTA SIMULADA
# ========================================

def simular_preparacion():

    flujo = contexto_actual().get("flujo_reclamo")

    if borrador_actual() is not None:
        st.warning(
            "Ya existe un borrador en la interfaz."
        )
        return

    if flujo is not None:
        st.warning(
            "Existe un reclamo conversacional "
            "en curso."
        )
        return

    try:
        coordinador = CoordinadorHerramientas(
            modelo=ModeloSimulado()
        )

        coordinador.procesar(
            "Preparar reclamo ficticio "
            "por baja presión."
        )

        nuevo = transferir_borrador_herramienta(
            contexto_herramientas=coordinador.contexto,
            borrador_interfaz=borrador_actual(),
            flujo_conversacional=flujo
        )

        contexto_actual()["borrador_interfaz"] = nuevo

        st.rerun()

    except (ValueError, TypeError) as error:

        logger.error(
            "Error de simulación: %s",
            type(error).__name__
        )

        st.error(
            "No pude preparar el borrador "
            "de demostración."
        )


# ========================================
# INTERFAZ DEL FORMULARIO
# ========================================

def mostrar_formulario():

    st.subheader("Registrar un problema")

    st.caption(
        "Datos ficticios · Sin utilizar OpenAI"
    )

    if st.button(
        "Simular preparación con IA",
        key="simular_reclamo_v2"
    ):
        simular_preparacion()

    borrador = borrador_actual()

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
                nuevo = preparar_borrador_compartido(
                    tipo=tipo,
                    descripcion=descripcion,
                    ubicacion=ubicacion,
                    borrador_actual=borrador_actual(),
                    flujo_actual=contexto_actual().get(
                        "flujo_reclamo"
                    )
                )

                contexto_actual()[
                    "borrador_interfaz"
                ] = nuevo

                st.rerun()

            except ValueError as error:
                st.warning(str(error))

        return

    estado = borrador.get("estado")

    if estado == "pendiente_confirmacion":

        st.write("**Revisa tu solicitud:**")
        st.write("Tipo:", borrador["tipo"])
        st.write("Descripción:", borrador["descripcion"])
        st.write("Ubicación:", borrador["ubicacion"])

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("Confirmar solicitud"):
                confirmar_borrador(borrador)
                st.rerun()

        with col2:
            if st.button("Editar"):
                contexto_actual()[
                    "borrador_interfaz"
                ] = None
                st.rerun()

        with col3:
            if st.button("Cancelar solicitud"):
                cancelar_borrador(borrador)
                st.rerun()

    elif estado == "confirmado_sin_guardar":

        st.success(
            "Borrador confirmado. 💧"
        )

        st.write(
            "Todavía no está registrado en SQLite."
        )


        if st.button("Verificar registro anterior"):

            resultado = recuperar_estado_operacion(
                cliente_id=CLIENTE_DEMO_ID,
                contexto=contexto_actual(),
                borrador=borrador
            )

            if resultado["estado"] == "registrada":

                numero = resultado["solicitud_id"]

                borrador["estado"] = "registrado"
                borrador["solicitud_id"] = numero

                contexto_actual()[
                    "solicitud_consultada"
                ] = numero

                st.rerun()

            elif resultado["estado"] == "no_encontrada":

                st.info(
                    "No encontré una operación "
                    "confirmada para este token. 💧 "
                    "Puedes utilizar Guardar solicitud "
                    "para intentar el registro."
                )

            else:

                st.warning(
                    "No pude verificar el resultado. "
                    "Conservaré el borrador y su token. "
                    "No se realizará ningún registro "
                    "desde este botón."
                )

        if st.button(
            "Guardar solicitud",
            type="primary"
        ):
            guardar_borrador_formulario(borrador)

    elif estado == "registrado":

        st.success(
            "Solicitud registrada correctamente."
        )

        st.write(
            f"Número: #{borrador['solicitud_id']}"
        )

        if st.button("Registrar otra solicitud"):
            contexto_actual()[
                "borrador_interfaz"
            ] = None
            st.rerun()

    elif estado == "cancelado":

        st.info(
            "Cancelaste el borrador antes "
            "de registrarlo."
        )

        if st.button("Crear otro borrador"):
            contexto_actual()[
                "borrador_interfaz"
            ] = None
            st.rerun()

    else:
        st.error(
            "Estado de borrador no reconocido. "
            "No se realizará ninguna escritura."
        )


# ========================================
# INTERFAZ DE CONVERSACIÓN
# ========================================

def mostrar_chat():

    st.divider()

    for mensaje in st.session_state.v2_mensajes:
        with st.chat_message(mensaje["role"]):

            if mensaje["role"] == "user":
                st.write(mensaje["content"])
            else:
                st.markdown(mensaje["content"])

    pregunta = st.chat_input(
        "Escribe un mensaje..."
    )

    if pregunta is None or not pregunta.strip():
        return

    guardar_mensaje("user", pregunta)

    try:
        respuesta = procesar_reclamo_local(
            mensaje=pregunta,
            contexto=contexto_actual(),
            cliente_id=CLIENTE_DEMO_ID,
            borrador_interfaz=borrador_actual()
        )

        if respuesta is None:
            respuesta = (
                "Recibí tu mensaje. 💧\n\n"
                "En modo local puedes usar los botones "
                "para consultar facturación, consumos "
                "y solicitudes.\n\n"
                "También puedes escribir "
                "**quiero registrar un reclamo** "
                "para comenzar un registro guiado."
            )

    except Exception as error:

        logger.error(
            "Error de conversación: %s",
            type(error).__name__
        )

        respuesta = (
            "Tuve un inconveniente al procesar "
            "tu mensaje. 💧\n\n"
            "No puedo asegurar qué ocurrió con "
            "una operación pendiente. Si estabas "
            "registrando un reclamo, conserva "
            "esta conversación y verifica su estado."
        )

    guardar_mensaje("assistant", respuesta)
    st.rerun()


# ========================================
# EJECUCIÓN PRINCIPAL
# ========================================


try:
    iniciar_contexto()

    validar_cliente_sesion(
        contexto=st.session_state.v2_contexto,
        cliente_id=CLIENTE_DEMO_ID
    )

except ErrorSeguridadSesion:
    st.error(
        "No se puede continuar con esta sesión. "
        "El contexto no corresponde a un "
        "cliente de prueba verificado. 💧"
    )
    st.stop()

except ValueError:
    st.error(
        "Se detectaron estados de registro "
        "incompatibles. No se descartará "
        "la información."
    )
    st.stop()


st.title("💧 AquaIA Conversacional v2")

st.caption(
    "Modo local | Cliente Demo 03 | "
    "Datos ficticios | Sin créditos API"
)

with st.sidebar:

    st.subheader("Pruebas de AquaIA")

    st.info(
        "Cliente ficticio fijo. "
        "No existe autenticación real."
    )

    if st.button("Nueva conversación"):
        reiniciar_conversacion()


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


mostrar_formulario()
mostrar_chat()
