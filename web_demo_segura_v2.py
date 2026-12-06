
import binascii
import base64
import hmac
import io
import json
import os
import secrets
import threading
import time
from collections import defaultdict
from http.cookies import SimpleCookie
from urllib.parse import urlsplit


HTML = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AquaIA - Demostracion</title>
<link rel="stylesheet" href="/app.css">
<script src="/app.js" defer></script>
</head>
<body>
<main>
<h1>AquaIA</h1>
<p>Asistente de demostracion con datos 100% ficticios.</p>
<p class="notice">Modo offline. No se utiliza OpenAI real.</p>
<section id="mensajes" aria-live="polite"></section>
<form id="chat">
<label for="pregunta">Escribe tu consulta</label>
<input id="pregunta" maxlength="500" autocomplete="off"
  placeholder="¿Cuanto debo?" required>
<button type="submit">Enviar</button>
</form>
<button id="reiniciar" type="button">Nueva conversacion</button>
</main>
</body>
</html>"""

CSS = """
body{font-family:system-ui,Arial,sans-serif;
background:#f2f7fa;color:#153447;margin:0;padding:20px}
main{max-width:720px;margin:30px auto;background:white;
padding:25px;border-radius:16px}
h1{color:#08769c}.notice{color:#526874}
#mensajes{min-height:180px;border:1px solid #dde5eb;
padding:16px;margin:20px 0;white-space:pre-wrap}
p.mensaje{border-radius:10px;padding:12px;background:#edf5f8}
p.usuario{background:#e4f3ec}
form{display:flex;gap:8px;flex-wrap:wrap}
label{width:100%}input{flex:1;min-width:180px;padding:10px}
button{padding:10px 16px;cursor:pointer}
#reiniciar{margin-top:15px}
"""

JS = """
const lista = document.getElementById("mensajes");
const formulario = document.getElementById("chat");
const entrada = document.getElementById("pregunta");

function agregar(texto, clase) {
  const p = document.createElement("p");
  p.className = "mensaje " + clase;
  p.textContent = texto;
  lista.appendChild(p);
}

async function enviar(ruta, datos) {
  const r = await fetch(ruta, {
    method: "POST",
    credentials: "same-origin",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(datos)
  });
  const contenido = await r.json();
  if (!r.ok) {
    throw new Error(contenido.error || "Error de servidor");
  }
  return contenido;
}

formulario.addEventListener("submit", async (e) => {
  e.preventDefault();
  const texto = entrada.value.trim();
  if (!texto) return;
  agregar("Tú: " + texto, "usuario");
  entrada.value = "";
  entrada.disabled = true;
  try {
    const respuesta = await enviar("/api/chat", {mensaje: texto});
    agregar("AquaIA: " + respuesta.respuesta, "asistente");
  } catch (err) {
    agregar("No pude responder: " + err.message, "asistente");
  } finally {
    entrada.disabled = false;
    entrada.focus();
  }
});

document.getElementById("reiniciar").addEventListener("click",
async () => {
  try {
    await enviar("/api/reset", {});
    lista.replaceChildren();
    agregar("Conversación nueva iniciada.", "asistente");
  } catch (err) {
    agregar("No se pudo reiniciar.", "asistente");
  }
});
"""


class ConfiguracionInsegura(RuntimeError):
    pass


def crear_motor_demo():
    """
    Motor existente de AquaIA.
    Identidad FIJA: cliente ficticio 3.
    """
    from modules.multichannel_engine_v2 import (
        MotorMulticanalSimulado
    )
    from modules.demo_consumption_provider_v2 import (
        proveedor_consumo_demo
    )
    from modules.demo_read_tools_v2 import (
        ejecutar_lectura_demo
    )

    return MotorMulticanalSimulado(
        cliente_id=3,
        consumption_provider=proveedor_consumo_demo,
        read_provider=ejecutar_lectura_demo
    )


class WebAquaIASegura:
    def __init__(
        self,
        password,
        origen,
        motor_factory=None,
        produccion=False
    ):
        if not isinstance(password, str) or len(password) < 16:
            raise ConfiguracionInsegura(
                "La contraseña requiere al menos 16 caracteres."
            )

        if not isinstance(origen, str):
            raise ConfiguracionInsegura("Origen no válido.")

        partes = urlsplit(origen)
        if (
            not partes.hostname
            or partes.path not in ("", "/")
            or partes.query
            or partes.fragment
            or partes.username
            or partes.password
        ):
            raise ConfiguracionInsegura("Origen no válido.")

        if produccion and partes.scheme != "https":
            raise ConfiguracionInsegura(
                "La demostración pública requiere HTTPS."
            )

        if not produccion and (
            partes.scheme != "http"
            or partes.hostname not in ("127.0.0.1", "localhost")
        ):
            raise ConfiguracionInsegura(
                "En modo local se permite solo localhost."
            )

        if os.getenv("AQUAIA_ENABLE_REAL_TEST") == "YES":
            raise ConfiguracionInsegura(
                "Desactiva AQUAIA_ENABLE_REAL_TEST."
            )

        self.password = password
        self.origen = origen.rstrip("/")
        self.produccion = produccion
        self.motor_factory = motor_factory or crear_motor_demo
        self.sesiones = {}
        self.peticiones = defaultdict(list)
        self.fallos = defaultdict(list)
        self.lock = threading.RLock()

    def _respuesta(self, start, codigo, contenido, tipo, extra=()):
        if isinstance(contenido, str):
            contenido = contenido.encode("utf-8")
        headers = [
            ("Content-Type", tipo),
            ("Content-Length", str(len(contenido))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
            ("Referrer-Policy", "no-referrer"),
            ("X-Frame-Options", "DENY"),
            ("Content-Security-Policy",
             "default-src 'none'; script-src 'self'; "
             "style-src 'self'; connect-src 'self'; "
             "form-action 'self'; frame-ancestors 'none'"),
        ] + list(extra)
        start(codigo, headers)
        return [contenido]

    def _json(self, start, codigo, datos, extra=()):
        return self._respuesta(
            start, codigo,
            json.dumps(datos, ensure_ascii=False),
            "application/json; charset=utf-8", extra
        )

    def _autorizado(self, env):
        cabecera = env.get("HTTP_AUTHORIZATION", "")
        try:
            esquema, valor = cabecera.split(" ", 1)
            if esquema.lower() != "basic" or len(valor) > 2048:
                return False
            bruto = base64.b64decode(valor, validate=True)
            nombre, clave = bruto.decode("utf-8").split(":", 1)
            return (
                hmac.compare_digest(nombre, "demo")
                and hmac.compare_digest(clave, self.password)
            )
        except (
            ValueError,
            UnicodeError,
            TypeError,
            binascii.Error
        ):
            return False

    def _cookie(self, identificador):
        partes = [
            f"aquaia_demo={identificador}",
            "HttpOnly", "SameSite=Strict",
            "Path=/", "Max-Age=1800"
        ]
        if self.produccion:
            partes.append("Secure")
        return "; ".join(partes)

    def _id_sesion(self, env):
        try:
            c = SimpleCookie()
            c.load(env.get("HTTP_COOKIE", ""))
            valor = c.get("aquaia_demo")
            return valor.value if valor else None
        except Exception:
            return None

    def _limpiar(self, ahora):
        for sid, sesion in list(self.sesiones.items()):
            if ahora - sesion["ultima"] > 1800:
                del self.sesiones[sid]
        for diccionario, ventana in (
            (self.peticiones, 60),
            (self.fallos, 300)
        ):
            for ip in list(diccionario):
                diccionario[ip] = [
                    x for x in diccionario[ip]
                    if ahora - x < ventana
                ]
                if not diccionario[ip]:
                    del diccionario[ip]

    def _sesion_nueva(self):
        sid = secrets.token_urlsafe(32)
        self.sesiones[sid] = {
            "motor": self.motor_factory(),
            "ultima": time.monotonic()
        }
        return sid

    def __call__(self, env, start):
        ruta = env.get("PATH_INFO", "")
        metodo = env.get("REQUEST_METHOD", "GET")
        ip = env.get("REMOTE_ADDR", "desconocida")
        ahora = time.monotonic()

        with self.lock:
            self._limpiar(ahora)
            if len(self.fallos[ip]) >= 10:
                return self._json(
                    start, "429 Too Many Requests",
                    {"error": "Demasiados intentos."}
                )

        if not self._autorizado(env):
            with self.lock:
                self.fallos[ip].append(ahora)
            return self._respuesta(
                start, "401 Unauthorized",
                "Acceso restringido.",
                "text/plain; charset=utf-8",
                [("WWW-Authenticate",
                  'Basic realm="AquaIA Demo"')]
            )

        if metodo == "GET" and ruta == "/health":
            return self._json(start, "200 OK", {
                "estado": "ok", "modo": "offline"
            })

        if metodo == "GET" and ruta in ("/app.js", "/app.css"):
            contenido = JS if ruta == "/app.js" else CSS
            tipo = (
                "application/javascript; charset=utf-8"
                if ruta == "/app.js"
                else "text/css; charset=utf-8"
            )
            return self._respuesta(
                start, "200 OK", contenido, tipo
            )

        if metodo == "GET" and ruta == "/":
            with self.lock:
                sid = self._id_sesion(env)
                if sid not in self.sesiones:
                    if len(self.sesiones) >= 20:
                        return self._json(
                            start, "503 Service Unavailable",
                            {"error": "Demostración ocupada."}
                        )
                    sid = self._sesion_nueva()
                self.sesiones[sid]["ultima"] = ahora

            return self._respuesta(
                start, "200 OK", HTML,
                "text/html; charset=utf-8",
                [("Set-Cookie", self._cookie(sid))]
            )

        if metodo == "POST" and ruta in (
            "/api/chat", "/api/reset"
        ):
            # Evita solicitudes desde sitios de terceros.
            if env.get("HTTP_ORIGIN") != self.origen:
                return self._json(
                    start, "403 Forbidden",
                    {"error": "Origen no autorizado."}
                )

            if not env.get(
                "CONTENT_TYPE", ""
            ).lower().startswith("application/json"):
                return self._json(
                    start, "415 Unsupported Media Type",
                    {"error": "Se requiere JSON."}
                )

            try:
                longitud = int(env.get("CONTENT_LENGTH", "-1"))
                if not 0 <= longitud <= 2048:
                    raise ValueError()
                datos = json.loads(
                    env["wsgi.input"].read(longitud)
                )
                if not isinstance(datos, dict):
                    raise ValueError()
            except (ValueError, KeyError, UnicodeError):
                return self._json(
                    start, "400 Bad Request",
                    {"error": "Solicitud inválida."}
                )

            with self.lock:
                sid = self._id_sesion(env)
                if sid not in self.sesiones:
                    return self._json(
                        start, "403 Forbidden",
                        {"error": "Recarga la página."}
                    )

                self.peticiones[ip].append(ahora)
                if len(self.peticiones[ip]) > 20:
                    return self._json(
                        start, "429 Too Many Requests",
                        {"error": "Límite temporal alcanzado."}
                    )

                sesion = self.sesiones[sid]
                sesion["ultima"] = ahora

                if ruta == "/api/reset":
                    sesion["motor"] = self.motor_factory()
                    return self._json(
                        start, "200 OK", {"ok": True}
                    )

                mensaje = datos.get("mensaje")
                if (
                    not isinstance(mensaje, str)
                    or not 1 <= len(mensaje.strip()) <= 500
                ):
                    return self._json(
                        start, "400 Bad Request",
                        {"error": "Mensaje inválido."}
                    )

                try:
                    resultado = sesion["motor"].procesar(
                        mensaje.strip()
                    )
                    if isinstance(resultado, dict):
                        texto = (
                            resultado.get("respuesta")
                            or resultado.get("texto")
                        )
                    else:
                        texto = resultado

                    if not isinstance(texto, str):
                        raise ValueError("Formato no admitido.")

                except Exception:
                    return self._json(
                        start, "503 Service Unavailable",
                        {"error": "No pude procesar la consulta."}
                    )

            return self._json(
                start, "200 OK", {"respuesta": texto}
            )

        return self._json(
            start, "404 Not Found",
            {"error": "Ruta no disponible."}
        )


def crear_aplicacion_desde_entorno():
    return WebAquaIASegura(
        password=os.getenv("AQUAIA_DEMO_PASSWORD", ""),
        origen=os.getenv(
            "AQUAIA_PUBLIC_ORIGIN",
            "http://127.0.0.1:8790"
        ),
        produccion=(
            os.getenv("AQUAIA_ENV") == "production"
        )
    )
