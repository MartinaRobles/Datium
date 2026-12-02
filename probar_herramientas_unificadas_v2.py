
import json

from modules.unified_tools_v2 import (
    ejecutar_herramienta_unificada
)


contexto = {
    "cliente_sesion_id": 3,
    "ultimo_tema": None,
    "flujo_reclamo": None,
    "borrador_interfaz": None,
    "v2_tool_borrador": None
}


def probar(nombre, argumentos):
    salida = ejecutar_herramienta_unificada(
        nombre=nombre,
        argumentos=json.dumps(
            argumentos,
            ensure_ascii=False
        ),
        contexto=contexto,
        cliente_id=3
    )

    resultado = json.loads(salida)

    print("\nHerramienta:", nombre)
    print(
        json.dumps(
            resultado,
            indent=2,
            ensure_ascii=False
        )
    )


if __name__ == "__main__":

    probar("consultar_deuda", {})

    probar(
        "consultar_comparacion_consumo",
        {}
    )

    probar(
        "consultar_ultimo_reclamo",
        {}
    )

    probar(
        "preparar_borrador_reclamo",
        {
            "tipo": "Baja presión",
            "descripcion": (
                "Baja presión de agua "
                "desde esta mañana"
            ),
            "ubicacion": "Sector ficticio de prueba"
        }
    )

    probar(
        "consultar_borrador_reclamo",
        {}
    )

    # Intento deliberadamente prohibido.
    probar(
        "guardar_solicitud",
        {}
    )

    print(
        "\nBorrador interno preparado:",
        contexto["v2_tool_borrador"] is not None
    )
    print(
        "No se realizaron operaciones "
        "de escritura mediante este despachador."
    )
