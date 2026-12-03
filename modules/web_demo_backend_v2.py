
import json
import secrets
import threading
import time

from http.cookies import SimpleCookie
from pathlib import Path

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)


COOKIE_NAME = "aquaia_demo_session"
SESSION_SECONDS = 1800
MAX_SESIONES = 20
MAX_BODY_BYTES = 8192

PAGINA_HTML = (
    Path(__file__).resolve().parent.parent
    / "web"
    / "demo.html"
)


def crear_motor_web():
    """
    Cada sesión web recibe un motor propio.
    Solamente se usa el Cliente Demo 03.
    """
    return MotorMulticanalSimulado(
        cliente_id=3,
        consumption_provider=proveedor_consumo_demo,
        read_provider=ejecutar_lectura_demo
    )


class SesionWeb:
    def __init__(self):
        self.motor = crear_motor_web()
        self.lock = threading.Lock()
        self.expira = time.monotonic() + SESSION_SECONDS


def inicializar_web(servidor):
    servidor.web_sessions = {}
    servidor.web_sessions_lock = threading.Lock()


def limpiar_expiradas(servidor):
    ahora = time.monotonic()

    for token, sesion in list(
        servidor.web_sessions.items()
    ):
        if sesion.expira <= ahora:
            del servidor.web_sessions[token]


def obtener_cookie(manejador):
    cabeceras = manejador.headers.get_all(
        "Cookie", []
    )

    if len(cabeceras) != 1:
        return None

    cookie = SimpleCookie()

    try:
        cookie.load(cabeceras[0])
    except Exception:
        return None

    elemento = cookie.get(COOKIE_NAME)

    return elemento.value if elemento else None


def obtener_sesion_web(manejador):
    token = obtener_cookie(manejador)

    if not isinstance(token, str):
        return None

    servidor = manejador.server

    with servidor.web_sessions_lock:
        limpiar_expiradas(servidor)

        # Comparación sin diferencias observables
        # por prefijo entre tokens almacenados.
        sesion = None

        for valido, candidata in (
            servidor.web_sessions.items()
        ):
            if secrets.compare_digest(token, valido):
                sesion = candidata

        return sesion


def abrir_pagina(manejador):
    servidor = manejador.server

    if not PAGINA_HTML.is_file():
        manejador.responder_json(
            500,
            {"error": "pagina_no_disponible"}
        )
        return

    with servidor.web_sessions_lock:
        limpiar_expiradas(servidor)

        if len(servidor.web_sessions) >= MAX_SESIONES:
            manejador.responder_json(
                503,
                {"error": "limite_de_sesiones_demo"}
            )
            return

        # Nueva sesión al abrir la página.
        # No aceptamos un cliente_id del navegador.
        token = secrets.token_urlsafe(32)
        servidor.web_sessions[token] = SesionWeb()

    contenido = PAGINA_HTML.read_bytes()

    manejador.send_response(200)
    manejador.send_header(
        "Content-Type",
        "text/html; charset=utf-8"
    )
    manejador.send_header(
        "Content-Length",
        str(len(contenido))
    )
    manejador.send_header(
        "Set-Cookie",
        (
            f"{COOKIE_NAME}={token}; "
            "HttpOnly; SameSite=Strict; Path=/"
        )
    )
    manejador.send_header(
        "Cache-Control",
        "no-store"
    )
    manejador.send_header(
        "X-Content-Type-Options",
        "nosniff"
    )
    manejador.send_header(
        "X-Frame-Options",
        "DENY"
    )
    manejador.send_header(
        "Content-Security-Policy",
        (
            "default-src 'none'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "connect-src 'self'; "
            "base-uri 'none'; "
            "form-action 'none'; "
            "frame-ancestors 'none'"
        )
    )
    manejador.end_headers()
    manejador.wfile.write(contenido)


def atender_chat_web(manejador):
    sesion = obtener_sesion_web(manejador)

    if sesion is None:
        manejador.responder_json(
            401,
            {"error": "sesion_no_valida"}
        )
        return

    # Comprobación simple de origen para
    # el prototipo estrictamente local.
    puerto = manejador.server.server_address[1]
    origen_esperado = (
        f"http://127.0.0.1:{puerto}"
    )

    if manejador.headers.get("Origin") != origen_esperado:
        manejador.responder_json(
            403,
            {"error": "origen_no_permitido"}
        )
        return

    if manejador.headers.get("X-AquaIA-Web") != "1":
        manejador.responder_json(
            403,
            {"error": "cabecera_no_permitida"}
        )
        return

    tipo = manejador.headers.get(
        "Content-Type", ""
    ).split(";")[0].strip().lower()

    if tipo != "application/json":
        manejador.responder_json(
            415,
            {"error": "tipo_invalido"}
        )
        return

    if manejador.headers.get("Transfer-Encoding"):
        manejador.responder_json(
            400,
            {"error": "transporte_invalido"}
        )
        return

    longitudes = manejador.headers.get_all(
        "Content-Length", []
    )

    if len(longitudes) != 1:
        manejador.responder_json(
            400,
            {"error": "longitud_invalida"}
        )
        return

    try:
        longitud = int(longitudes[0])
    except ValueError:
        longitud = -1

    if longitud <= 0 or longitud > MAX_BODY_BYTES:
        manejador.responder_json(
            413,
            {"error": "tamano_invalido"}
        )
        return

    try:
        contenido = manejador.rfile.read(longitud)

        datos = json.loads(
            contenido.decode("utf-8")
        )
    except (ValueError, UnicodeError, TypeError):
        manejador.responder_json(
            400,
            {"error": "json_invalido"}
        )
        return

    if (
        not isinstance(datos, dict)
        or set(datos) != {"message"}
    ):
        manejador.responder_json(
            400,
            {"error": "campos_no_permitidos"}
        )
        return

    mensaje = datos["message"]

    if (
        not isinstance(mensaje, str)
        or not mensaje.strip()
        or len(mensaje) > 2000
    ):
        manejador.responder_json(
            400,
            {"error": "mensaje_invalido"}
        )
        return

    with sesion.lock:
        try:
            respuesta = sesion.motor.procesar(
                mensaje
            )
        except Exception:
            manejador.responder_json(
                500,
                {"error": "error_interno"}
            )
            return

        # Deslizamos el vencimiento tras
        # una solicitud autorizada.
        sesion.expira = (
            time.monotonic() + SESSION_SECONDS
        )

        manejador.responder_json(
            200,
            {"reply": respuesta}
        )
