
from modules.fake_model_v2 import ModeloSimulado

from modules.tool_cycle_v2 import (
    CoordinadorHerramientas
)


def main():

    modelo = ModeloSimulado()

    coordinador = CoordinadorHerramientas(
        modelo=modelo
    )

    print("\n--- CICLO DE HERRAMIENTAS AQUAIA ---")

    mensaje = (
        "Quiero reportar baja presión de agua."
    )

    print("\nCliente:", mensaje)

    respuesta = coordinador.procesar(mensaje)

    print("\nAquaIA:", respuesta)

    borrador = coordinador.contexto[
        "v2_tool_borrador"
    ]

    print("\n--- VERIFICACIÓN INTERNA ---")
    print("Borrador creado:", borrador is not None)

    if borrador:
        print("Estado:", borrador["estado"])

    print("Historial:", len(coordinador.historial))
    print("No se han ejecutado escrituras en SQLite.")


if __name__ == "__main__":
    main()
