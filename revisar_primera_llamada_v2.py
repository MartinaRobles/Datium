
from modules.first_live_readiness_v2 import (
    auditar_primera_llamada
)


def main():

    print("\n" + "=" * 52)
    print("AQUAIA V2 - AUDITORIA DE CONEXION REAL")
    print("=" * 52)

    datos = auditar_primera_llamada()

    print(
        "\nAuditoria:",
        "OK" if datos["auditoria_correcta"]
        else "ERROR"
    )

    print(
        "SDK instalado:",
        "SI" if datos["sdk_instalado"]
        else "NO"
    )

    print("Modelo:", datos["modelo"])

    print(
        "Limite de salida:",
        datos["tokens_maximos"],
        "tokens"
    )

    print(
        "Herramientas:",
        datos["herramientas"]
    )

    print(
        "Almacenamiento:",
        datos["almacenamiento"]
    )

    if datos["habilitacion_ambiental_activa"]:
        print(
            "\nADVERTENCIA: "
            "AQUAIA_ENABLE_REAL_TEST "
            "esta habilitada."
        )
        print(
            "Deshabilitala antes de "
            "continuar con la demo."
        )
    else:
        print(
            "\nEjecucion real: "
            "NO HABILITADA"
        )

    print(
        "Llamadas reales de esta auditoria:",
        datos["llamadas_reales_realizadas"]
    )

    print(
        "\nEsta auditoria no utiliza "
        "la clave API ni accede a Internet."
    )


if __name__ == "__main__":
    main()
