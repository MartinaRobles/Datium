
from modules.controlled_openai_client_v2 import (
    version_sdk_instalado,
    configuracion_controlada,
    ejecutar_cliente_controlado
)

from modules.openai_live_preflight_v2 import (
    estado_preparacion
)


def main():

    print("\n" + "=" * 50)
    print("AQUAIA V2 - CLIENTE OPENAI CONTROLADO")
    print("=" * 50)

    sdk = version_sdk_instalado()

    print(
        "SDK de OpenAI:",
        sdk if sdk else "No instalado"
    )

    preparacion = estado_preparacion()

    print(
        "Clave configurada:",
        "SI" if preparacion["clave_configurada"]
        else "NO"
    )

    configuracion = configuracion_controlada()

    print("\nCONFIGURACION PREVISTA:")

    print(
        "Modelo:",
        configuracion["modelo"]
    )

    print(
        "Timeout:",
        configuracion["timeout_segundos"],
        "segundos"
    )

    print(
        "Reintentos:",
        configuracion["max_reintentos"]
    )

    print(
        "Maximo tokens de respuesta:",
        configuracion["max_output_tokens"]
    )

    print("\nOpenAI real: BLOQUEADO")

    resultado = ejecutar_cliente_controlado()

    print("\nRESPUESTA LOCAL:")
    print(resultado["respuesta"])

    print(
        "\nLlamadas simuladas:",
        resultado["llamadas_simuladas"]
    )

    print(
        "Llamadas reales:",
        resultado["llamadas_reales"]
    )


if __name__ == "__main__":
    main()
