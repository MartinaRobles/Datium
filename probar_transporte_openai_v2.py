
from modules.openai_http_transport_v2 import (
    ejecutar_transporte_simulado
)


def main():

    print("\n" + "=" * 48)
    print("AQUAIA V2 - OPENAI SDK HTTP SIMULADO")
    print("=" * 48)

    print("Clave real: NO UTILIZADA")
    print("Conexion a OpenAI: DESACTIVADA")
    print("Datos: SINTETICOS")

    resultado = ejecutar_transporte_simulado()

    print("\nRESPUESTA:")
    print(resultado["respuesta"])

    print(
        "\nSolicitudes HTTP interceptadas:",
        resultado["llamadas_interceptadas"]
    )

    print(
        "Solicitudes reales:",
        resultado["llamadas_reales"]
    )

    print("\nCOMPROBACION DE ERRORES:")

    for codigo in (401, 429, 500):
        prueba = ejecutar_transporte_simulado(
            estado_http=codigo
        )

        print(
            "HTTP",
            codigo,
            "- interceptadas:",
            prueba["llamadas_interceptadas"]
        )

    print("\nOpenAI real permanece bloqueado.")


if __name__ == "__main__":
    main()
