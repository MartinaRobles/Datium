
import os

from web_demo_segura_v2 import (
    crear_aplicacion_desde_entorno
)


def main():
    try:
        from waitress import serve
    except ImportError:
        raise SystemExit(
            "Instala Waitress con: "
            "python -m pip install waitress"
        )

    # La aplicacion comprueba contraseña,
    # origen y bloqueo de OpenAI real.
    app = crear_aplicacion_desde_entorno()

    ambiente = os.getenv("AQUAIA_ENV", "local")

    if ambiente != "local":
        raise SystemExit(
            "Este iniciador es solo para "
            "pruebas locales. El despliegue "
            "se configurara por separado."
        )

    print("\nAquaIA Demo Segura")
    print("URL: http://127.0.0.1:8790/")
    print("Usuario: demo")
    print("Contraseña: variable de entorno")
    print("Motor: offline")
    print("OpenAI real: desactivado")
    print("\nPresiona Ctrl+C para finalizar.")

    serve(
        app,
        host="127.0.0.1",
        port=8790,
        threads=4
    )


if __name__ == "__main__":
    main()
