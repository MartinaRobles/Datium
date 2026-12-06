
import ipaddress
import os
from urllib.parse import urlsplit

from web_demo_segura_v2 import (
    WebAquaIASegura,
    ConfiguracionInsegura,
)


class ErrorDespliegue(ValueError):
    pass


def verificar_configuracion(entorno=None):
    """
    Verifica configuracion de produccion.

    No lee OPENAI_API_KEY.
    No se conecta a Internet.
    No inicia el servidor.
    """

    if entorno is None:
        entorno = os.environ

    if entorno.get("AQUAIA_ENV") != "production":
        raise ErrorDespliegue(
            "AQUAIA_ENV debe ser production."
        )

    if entorno.get(
        "AQUAIA_ENABLE_REAL_TEST"
    ) == "YES":
        raise ErrorDespliegue(
            "Desactiva las pruebas OpenAI reales."
        )

    if entorno.get(
        "AQUAIA_OPENAI_MODE", "disabled"
    ).lower() not in ("disabled", "mock"):
        raise ErrorDespliegue(
            "Modo OpenAI no autorizado."
        )

    clave = entorno.get(
        "AQUAIA_DEMO_PASSWORD", ""
    )

    if not isinstance(clave, str) or len(clave) < 24:
        raise ErrorDespliegue(
            "Configura una contraseña "
            "de al menos 24 caracteres."
        )

    origen = entorno.get(
        "AQUAIA_PUBLIC_ORIGIN", ""
    )

    try:
        partes = urlsplit(origen)
        host = partes.hostname
        puerto_origen = partes.port
    except (TypeError, ValueError):
        raise ErrorDespliegue(
            "Origen HTTPS invalido."
        )

    if (
        partes.scheme != "https"
        or not host
        or not partes.netloc
        or partes.username is not None
        or partes.password is not None
        or puerto_origen not in (None, 443)
        or partes.path not in ("", "/")
        or partes.query
        or partes.fragment
        or "." not in host
        or host.endswith(".invalid")
        or host.endswith(".example")
        or host.endswith(".test")
        or host.endswith(".localhost")
    ):
        raise ErrorDespliegue(
            "Configura la URL HTTPS publica "
            "exacta, sin rutas adicionales."
        )

    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ErrorDespliegue(
            "No se permite una IP como origen."
        )

    puerto_texto = entorno.get(
        "PORT", "10000"
    )

    try:
        puerto = int(puerto_texto)
    except (TypeError, ValueError):
        raise ErrorDespliegue(
            "PORT debe ser numerico."
        )

    if not 1 <= puerto <= 65535:
        raise ErrorDespliegue(
            "PORT fuera de rango."
        )

    return {
        "origen": origen.rstrip("/"),
        "host": host.lower(),
        "password": clave,
        "port": puerto,
    }


def crear_aplicacion_publica(
    entorno=None,
    motor_factory=None
):
    """
    Crea la app WSGI.

    /healthz es publico y no entrega
    informacion de clientes.

    El resto utiliza las protecciones
    del paso 24.28.
    """

    config = verificar_configuracion(
        entorno
    )

    app = WebAquaIASegura(
        password=config["password"],
        origen=config["origen"],
        motor_factory=motor_factory,
        produccion=True
    )

    host_permitido = config["host"]

    def aplicacion(env, start_response):
        host_recibido = env.get(
            "HTTP_HOST", ""
        ).lower()

        # Nunca confiar en Host o en
        # X-Forwarded-Host enviados por
        # un visitante.
        if host_recibido not in (
            host_permitido,
            host_permitido + ":443"
        ):
            contenido = b"Solicitud invalida."

            start_response(
                "400 Bad Request",
                [
                    ("Content-Type",
                     "text/plain; charset=utf-8"),
                    ("Content-Length",
                     str(len(contenido))),
                    ("Cache-Control", "no-store")
                ]
            )
            return [contenido]

        def iniciar_seguro(estado, cabeceras):
            cabeceras = list(cabeceras)
            cabeceras.append((
                "Strict-Transport-Security",
                "max-age=31536000"
            ))
            start_response(estado, cabeceras)

        if (
            env.get("PATH_INFO") == "/healthz"
            and env.get("REQUEST_METHOD") == "GET"
        ):
            contenido = b"ok"

            iniciar_seguro(
                "200 OK",
                [
                    ("Content-Type",
                     "text/plain; charset=utf-8"),
                    ("Content-Length", "2"),
                    ("Cache-Control", "no-store"),
                    ("X-Content-Type-Options",
                     "nosniff")
                ]
            )
            return [contenido]

        return app(env, iniciar_seguro)

    return aplicacion


def main():
    try:
        from waitress import serve
    except ImportError:
        raise SystemExit(
            "Instala Waitress con: "
            "python -m pip install waitress"
        )

    try:
        config = verificar_configuracion()
        app = crear_aplicacion_publica()
    except (
        ErrorDespliegue,
        ConfiguracionInsegura
    ) as error:
        raise SystemExit(
            "Configuracion insegura: " + str(error)
        )

    print("AquaIA - demostracion protegida")
    print("Modo: offline")
    print("OpenAI real: desactivado")
    print("Datos: sinteticos")
    print("Puerto:", config["port"])

    # Render envia las peticiones HTTPS
    # al puerto HTTP interno de Waitress.
    serve(
        app,
        host="0.0.0.0",
        port=config["port"],
        threads=4
    )


if __name__ == "__main__":
    main()
