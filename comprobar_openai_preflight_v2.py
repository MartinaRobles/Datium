
from modules.openai_live_preflight_v2 import (
    estado_preparacion,
    ejecutar_preflight
)


def main():
    print("\n" + "=" * 48)
    print("AQUAIA V2 - PREPARACION OPENAI")
    print("=" * 48)

    estado = estado_preparacion()

    print(
        "Clave configurada:",
        "SI" if estado["clave_configurada"]
        else "NO"
    )

    print("Conexion real: DESACTIVADA")
    print("Modo de prueba: MOCK")
    print("Datos: SINTETICOS")

    resultado = ejecutar_preflight()

    print("\nRESPUESTA SIMULADA:")
    print(resultado["respuesta"])

    print(
        "\nLlamadas simuladas:",
        resultado["llamadas_simuladas"]
    )

    print(
        "Llamadas reales:",
        resultado["llamadas_reales"]
    )

    print("\nNo se consumieron creditos.")


if __name__ == "__main__":
    main()
