
from api_aquaia_v2 import crear_servidor


PUERTO_PRUEBA = 8766


def main():
    servidor = crear_servidor(
        puerto=PUERTO_PRUEBA
    )

    print("\n" + "=" * 50)
    print("AQUAIA V2 - SERVIDOR WEB DE DIAGNOSTICO")
    print("=" * 50)

    print("\nServidor iniciado correctamente.")

    print("\nAbre estas direcciones:")
    print(
        f"http://127.0.0.1:{PUERTO_PRUEBA}/health"
    )
    print(
        f"http://127.0.0.1:{PUERTO_PRUEBA}/"
    )

    print("\nDatos: 100% sinteticos")
    print("OpenAI: desactivado")
    print("SQLite principal: no utilizada")
    print("\nPresiona Ctrl+C para detenerlo.")

    try:
        servidor.serve_forever()

    except KeyboardInterrupt:
        print("\nServidor detenido.")

    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
