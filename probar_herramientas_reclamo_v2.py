
import json

from modules.ai_complaint_tools_v2 import (
    ejecutar_herramienta_reclamo
)


def main():

    contexto = {
        "v2_tool_borrador": None
    }

    print("\n--- AQUAIA: SIMULACIÓN FUNCTION CALLING ---")

    argumentos = json.dumps({
        "tipo": "Baja presión",
        "descripcion": (
            "Baja presión de agua "
            "desde esta mañana"
        ),
        "ubicacion": "Sector ficticio AquaIA"
    }, ensure_ascii=False)

    print("\n1. Preparando borrador...")

    respuesta = ejecutar_herramienta_reclamo(
        nombre="preparar_borrador_reclamo",
        argumentos=argumentos,
        contexto=contexto
    )

    print(respuesta)

    print("\n2. Consultando el borrador...")

    respuesta = ejecutar_herramienta_reclamo(
        nombre="consultar_borrador_reclamo",
        argumentos="{}",
        contexto=contexto
    )

    print(respuesta)

    print("\n3. Probando una función prohibida...")

    respuesta = ejecutar_herramienta_reclamo(
        nombre="guardar_solicitud",
        argumentos="{}",
        contexto=contexto
    )

    print(respuesta)

    print("\nSimulación finalizada.")
    print("No se realizaron escrituras en SQLite.")


if __name__ == "__main__":
    main()
