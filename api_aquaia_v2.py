
import json
import secrets
import threading

from http.server import (
    BaseHTTPRequestHandler,
    ThreadingHTTPServer
)

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)

from pathlib import Path

from modules.web_demo_backend_v2 import (
    inicializar_web,
    abrir_pagina,
    atender_chat_web
)


HOST = "127.0.0.1"
PUERTO = 8765
MAX_BYTES = 8192


class SesionDemo:
    def __init__(self, cliente_id):
        self.motor = MotorMulticanalSimulado(
            cliente_id=cliente_id,
            consumption_provider=proveedor_consumo_demo,
            read_provider=ejecutar_lectura_demo
        )
        self.lock = threading.Lock()


def crear_sesiones():
    """
    Genera credenciales temporales solo
    para dos clientes ficticios.

    Los tokens no se almacenan en SQLite.
    """
    return {
        secrets.token_urlsafe(32): SesionDemo(3),
        secrets.token_urlsafe(32): SesionDemo(8)
    }


class ManejadorAquaIA(BaseHTTPRequestHandler):

    def log_message(self, formato, *args):
        # Evita registrar rutas, cabeceras
        # o contenido de las solicitudes.
        pass

    def responder_json(self, codigo, datos):
        contenido = json.dumps(
            datos,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(codigo)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header(
            "Content-Length",
            str(len(contenido))
        )
        self.send_header(
            "Cache-Control",
            "no-store"
        )
        self.send_header(
            "X-Content-Type-Options",
            "nosniff"
        )
        self.end_headers()
        self.wfile.write(contenido)

    def obtener_sesion(self):
        cabeceras = self.headers.get_all(
            "Authorization", []
        )

        if len(cabeceras) != 1:
            return None

        autorizacion = cabeceras[0]

        if not autorizacion.startswith("Bearer "):
            return None

        token = autorizacion[len("Bearer "):]

        # Nunca permitimos que el mensaje
        # elija el cliente o la sesión.
        for token_valido, sesion in (
            self.server.sesiones.items()
        ):
            if secrets.compare_digest(
                token,
                token_valido
            ):
                return sesion

        return None

    
    def do_GET(self):

        if self.path == "/health":
            self.responder_json(
                200,
                {
                    "status": "ok",
                    "mode": "synthetic_offline"
                }
            )
            return

        if self.path in ("/", "/demo"):
            abrir_pagina(self)
            return

        archivos = {
            "/demo.css": (
                "demo.css",
                "text/css; charset=utf-8"
            ),
            "/demo.js": (
                "demo.js",
                "text/javascript; charset=utf-8"
            )
        }

        if self.path in archivos:
            nombre, tipo = archivos[self.path]

            ruta = (
                Path(__file__).resolve().parent
                / "web"
                / nombre
            )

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
                "Cache-Control",
                "no-store"
            )
            self.send_header(
                "X-Content-Type-Options",
                "nosniff"
            )
            self.end_headers()
            self.wfile.write(contenido)
            return

        self.responder_json(
            404,
            {"error": "ruta_no_encontrada"}
        )


    def do_POST(self):

        if self.path == "/web/chat":
            atender_chat_web(self)
            return

        if self.path != "/v1/chat":
            self.responder_json(
                404,
                {"error": "ruta_no_encontrada"}
            )
            return

        sesion = self.obtener_sesion()

        if sesion is None:
            self.responder_json(
                401,
                {"error": "no_autorizado"}
            )
            return

        tipo = self.headers.get(
            "Content-Type", ""
        ).split(";")[0].strip().lower()

        if tipo != "application/json":
            self.responder_json(
                415,
                {"error": "tipo_contenido_invalido"}
            )
            return

        # Rechazamos cuerpos sin longitud
        # o formatos de transporte inesperados.
        if self.headers.get(
            "Transfer-Encoding"
        ):
            self.responder_json(
                400,
                {"error": "transporte_no_permitido"}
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

        if longitud <= 0 or longitud > MAX_BYTES:
            self.responder_json(
                413,
                {"error": "tamano_invalido"}
            )
            return

        try:
            cuerpo = self.rfile.read(
                longitud
            )

            datos = json.loads(
                cuerpo.decode("utf-8")
            )

        except (
            UnicodeError,
            ValueError,
            TypeError
        ):
            self.responder_json(
                400,
                {"error": "json_invalido"}
            )
            return

        # Prohibimos campos adicionales:
        # cliente_id, cuenta_id, token, etc.
        if (
            not isinstance(datos, dict)
            or set(datos) != {"message"}
        ):
            self.responder_json(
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
            self.responder_json(
                400,
                {"error": "mensaje_invalido"}
            )
            return

        # Serializamos las operaciones que
        # pertenecen a una misma sesión.
        with sesion.lock:
            motor = sesion.motor

            inicio_eventos = len(
                motor.eventos_herramientas
            )

            try:
                respuesta = motor.procesar(
                    mensaje
                )
            except Exception:
                self.responder_json(
                    500,
                    {"error": "error_interno"}
                )
                return

            eventos = (
                motor.eventos_herramientas[
                    inicio_eventos:
                ]
            )

            # Solo campos públicos y
            # metadatos de herramientas.
            self.responder_json(
                200,
                {
                    "reply": respuesta,
                    "events": eventos
                }
            )


def crear_servidor(puerto=PUERTO):

    servidor = ThreadingHTTPServer(
        (HOST, puerto),
        ManejadorAquaIA
    )

    servidor.daemon_threads = True
    
    servidor.sesiones = crear_sesiones()

    # Sesiones de navegador independientes
    # de los tokens Bearer de la API.
    inicializar_web(servidor)

    return servidor



def main():

    servidor = crear_servidor()

    print("\nAquaIA API - DEMOSTRACION LOCAL")
    print("OpenAI: DESACTIVADO")
    print("SQLite principal: NO UTILIZADA")
    print(
        f"Servidor: http://{HOST}:{PUERTO}"
    )

    print("\nCREDENCIALES TEMPORALES")
    print(
        "Solo para pruebas locales. "
        "No compartas estos tokens."
    )

    for token, sesion in (
        servidor.sesiones.items()
    ):
        print(
            "Cliente Demo",
            sesion.motor.cliente_id,
            "- token:",
            token
        )

    print("\nPresiona Ctrl+C para cerrar.")

    try:
        servidor.serve_forever()

    except KeyboardInterrupt:
        print("\nServidor detenido.")

    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
