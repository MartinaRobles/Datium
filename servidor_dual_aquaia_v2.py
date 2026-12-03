
import json
import secrets
import threading
import time

from http.cookies import SimpleCookie
from pathlib import Path

from api_aquaia_v2 import (
    crear_servidor,
    ManejadorAquaIA
)

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.openai_activation_guard_v2 import (
    crear_puente_controlado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)
from modules.dual_sdk_simulator_v2 import (
    crear_cliente_sdk_simulado
)


PUERTO_DUAL = 8767
COOKIE_DUAL = "aquaia_dual_session"
DURACION = 1800
MAX_SESIONES = 20
MAX_CUERPO = 8192

RUTA_WEB = (
    Path(__file__).resolve().parent / "web"
)


class SesionDual:

    def __init__(self):
        # Solo Cliente Demo 03.
        self.offline = MotorMulticanalSimulado(
            cliente_id=3,
            consumption_provider=(
                proveedor_consumo_demo
            ),
            read_provider=ejecutar_lectura_demo
        )

        self.mock = crear_puente_controlado(
            cliente_id=3,
            contexto={
                "cliente_sesion_id": 3,
                "flujo_reclamo": None,
                "borrador_interfaz": None,
                "v2_tool_borrador": None
            },
            cliente_mock=crear_cliente_sdk_simulado(),
            modo="mock"
        )

        self.lock = threading.Lock()
        self.expira = time.monotonic() + DURACION


def limpiar_sesiones(servidor):
    ahora = time.monotonic()

    for token, sesion in list(
        servidor.sesiones_duales.items()
    ):
        if sesion.expira <= ahora:
            del servidor.sesiones_duales[token]


class ManejadorDual(ManejadorAquaIA):

    def obtener_sesion_dual(self):
        cabeceras = self.headers.get_all(
            "Cookie", []
        )

        if len(cabeceras) != 1:
            return None

        cookie = SimpleCookie()

        try:
            cookie.load(cabeceras[0])
        except Exception:
            return None

        elemento = cookie.get(COOKIE_DUAL)

        if elemento is None:
            return None

        token = elemento.value

        with self.server.lock_dual:
            limpiar_sesiones(self.server)

            for valido, sesion in (
                self.server.sesiones_duales.items()
            ):
                if secrets.compare_digest(
                    token, valido
                ):
                    return sesion

        return None

    def servir_archivo(self, nombre, tipo):
        ruta = RUTA_WEB / nombre

        if not ruta.is_file():
            self.responder_json(
                404,
                {"error": "archivo_no_encontrado"}
            )
            return

        contenido = ruta.read_bytes()

        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header(
            "Content-Length",
            str(len(contenido))
        )
        self.send_header(
            "Cache-Control", "no-store"
        )
        self.send_header(
            "X-Content-Type-Options", "nosniff"
        )
        self.end_headers()
        self.wfile.write(contenido)

    def abrir_dual(self):
        ruta = RUTA_WEB / "dual.html"

        if not ruta.is_file():
            self.responder_json(
                500,
                {"error": "pagina_no_disponible"}
            )
            return

        with self.server.lock_dual:
            limpiar_sesiones(self.server)

            if (
                len(self.server.sesiones_duales)
                >= MAX_SESIONES
            ):
                self.responder_json(
                    503,
                    {"error": "limite_sesiones"}
                )
                return

            token = secrets.token_urlsafe(32)

            self.server.sesiones_duales[token] = (
                SesionDual()
            )

        contenido = ruta.read_bytes()

        self.send_response(200)
        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )
        self.send_header(
            "Content-Length",
            str(len(contenido))
        )
        self.send_header(
            "Set-Cookie",
            (
                f"{COOKIE_DUAL}={token}; "
                "HttpOnly; SameSite=Strict; Path=/"
            )
        )
        self.send_header(
            "Cache-Control", "no-store"
        )
        self.send_header(
            "X-Content-Type-Options", "nosniff"
        )
        self.send_header(
            "X-Frame-Options", "DENY"
        )
        self.send_header(
            "Content-Security-Policy",
            (
                "default-src 'none'; "
                "script-src 'self'; "
                "style-src 'self'; "
                "connect-src 'self'; "
                "base-uri 'none'; "
                "frame-ancestors 'none'"
            )
        )
        self.end_headers()
        self.wfile.write(contenido)

    def do_GET(self):
        if self.path == "/dual":
            return self.abrir_dual()

        if self.path == "/dual.js":
            return self.servir_archivo(
                "dual.js",
                "text/javascript; charset=utf-8"
            )

        # /health y la web anterior
        # mantienen su comportamiento.
        return super().do_GET()

    def do_POST(self):
        if self.path != "/dual/chat":
            return super().do_POST()

        sesion = self.obtener_sesion_dual()

        if sesion is None:
            self.responder_json(
                401,
                {"error": "sesion_no_valida"}
            )
            return

        puerto = self.server.server_address[1]
        origen = f"http://127.0.0.1:{puerto}"

        if self.headers.get("Origin") != origen:
            self.responder_json(
                403,
                {"error": "origen_no_permitido"}
            )
            return

        if self.headers.get("X-AquaIA-Dual") != "1":
            self.responder_json(
                403,
                {"error": "cabecera_no_permitida"}
            )
            return

        tipo = self.headers.get(
            "Content-Type", ""
        ).split(";")[0].strip().lower()

        if tipo != "application/json":
            self.responder_json(
                415,
                {"error": "tipo_invalido"}
            )
            return

        if self.headers.get("Transfer-Encoding"):
            self.responder_json(
                400,
                {"error": "transporte_invalido"}
            )
            return

        longitudes = self.headers.get_all(
            "Content-Length", []
        )

        if len(longitudes) != 1:
            self.responder_json(
                400,
                {"error": "longitud_invalida"}
            )
            return

        try:
            longitud = int(longitudes[0])
        except ValueError:
            longitud = -1

        if longitud <= 0 or longitud > MAX_CUERPO:
            self.responder_json(
                413,
                {"error": "tamano_invalido"}
            )
            return

        try:
            datos = json.loads(
                self.rfile.read(longitud).decode(
                    "utf-8"
                )
            )
        except (ValueError, UnicodeError, TypeError):
            self.responder_json(
                400,
                {"error": "json_invalido"}
            )
            return

        if (
            not isinstance(datos, dict)
            or set(datos) != {"message", "mode"}
        ):
            self.responder_json(
                400,
                {"error": "campos_no_permitidos"}
            )
            return

        mensaje = datos["message"]
        modo = datos["mode"]

        if modo not in ("offline", "mock"):
            self.responder_json(
                400,
                {"error": "modo_no_permitido"}
            )
            return

        if (
            not isinstance(mensaje, str)
            or not mensaje.strip()
            or len(mensaje) > 2000
        ):
            self.responder_json(
                400,
                {"error": "mensaje_invalido"}
            )
            return

        with sesion.lock:
            try:
                if modo == "offline":
                    motor = sesion.offline

                    antes = len(
                        motor.eventos_herramientas
                    )

                    respuesta = motor.procesar(
                        mensaje
                    )

                    eventos = (
                        motor.eventos_herramientas[
                            antes:
                        ]
                    )

                else:
                    respuesta = sesion.mock.procesar(
                        mensaje
                    )
                    eventos = sesion.mock.eventos

            except Exception:
                self.responder_json(
                    500,
                    {"error": "error_interno"}
                )
                return

            sesion.expira = (
                time.monotonic() + DURACION
            )

            self.responder_json(
                200,
                {
                    "mode": modo,
                    "reply": respuesta,
                    "events": eventos
                }
            )


def crear_servidor_dual(puerto=PUERTO_DUAL):
    servidor = crear_servidor(puerto=puerto)

    # Reutiliza el servidor HTTP
    # local existente sin modificarlo.
    servidor.RequestHandlerClass = ManejadorDual

    servidor.sesiones_duales = {}
    servidor.lock_dual = threading.Lock()

    return servidor


def main():
    servidor = crear_servidor_dual()

    print("\nAQUAIA V2 - DEMOSTRACION DUAL")
    print("OpenAI real: DESACTIVADO")
    print("Datos: SINTETICOS")
    print("SQLite principal: NO UTILIZADA")
    print(
        "Web: http://127.0.0.1:8767/dual"
    )
    print(
        "Estado: http://127.0.0.1:8767/health"
    )
    print("\nCtrl+C para detener.")

    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
