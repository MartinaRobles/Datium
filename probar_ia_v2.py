
from modules.ai_conversation_v2 import (
    AquaIAConversacional
)


def main():

    # Cliente Demo 03:
    # solo para el entorno de prueba.
    aquaia = AquaIAConversacional(cliente_id=3)

    print("\nAquaIA Conversacional v2")
    print("Escribe 'salir' para terminar.\n")

    while True:

        pregunta = input("Tú: ").strip()

        if pregunta.lower() == "salir":
            break

        try:
            respuesta = aquaia.responder(pregunta)
            print("\nAquaIA:", respuesta, "\n")

        except Exception as error:
            # No mostramos información sensible
            # ni el contenido de las solicitudes.
            print(
                "\nError técnico:",
                type(error).__name__
            )
            print(
                "No se pudo completar esta consulta.\n"
            )


if __name__ == "__main__":
    main()
