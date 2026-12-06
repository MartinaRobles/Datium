
import sys

from modules.openai_real_once_v2 import (
    EjecutorUnaLlamada,
    FRASE_AUTORIZACION,
    PruebaRealNoAutorizada
)


def main():
    ejecutor = EjecutorUnaLlamada()

    print("\nAQUAIA V2 - PRIMERA PRUEBA OPENAI")

    if len(sys.argv) == 1:
        estado = ejecutor.preparar()

        print("\nMODO REVISION - SIN RED")
        print("Modelo:", estado["modelo"])
        print(
            "Maximo tokens:",
            estado["max_output_tokens"]
        )
        print(
            "Herramientas:",
            estado["herramientas"]
        )
        print(
            "Store:",
            estado["store"]
        )
        print("Llamadas reales: 0")
        print("\nNo se utilizo la clave API.")
        return

    if sys.argv != [
        sys.argv[0],
        "--live"
    ]:
        raise SystemExit(
            "Argumentos no permitidos."
        )

    print("\nATENCION:")
    print(
        "Se intentara enviar UNA pregunta "
        "sintetica a OpenAI."
    )
    print(
        "Esta operacion puede consumir "
        "creditos de API."
    )

    print("\nEscribe exactamente:")
    print(FRASE_AUTORIZACION)

    confirmacion = input(
        "\nConfirmacion: "
    )

    try:
        resultado = ejecutor.ejecutar(
            autorizacion=confirmacion
        )

    except PruebaRealNoAutorizada:
        print(
            "\nPrueba bloqueada. "
            "No se envio la solicitud."
        )
        raise SystemExit(1)

    if resultado["correcto"]:
        print("\nRESPUESTA DE OPENAI:")
        print(resultado["texto"])

    else:
        print("\nPRUEBA NO COMPLETADA")
        print("Motivo:", resultado["motivo"])
        print("No se realizaran reintentos.")


if __name__ == "__main__":
    main()
