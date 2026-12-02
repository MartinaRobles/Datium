
import streamlit as st

from openai import (
    OpenAI,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
    APIConnectionError,
    APIStatusError
)


def probar_conexion():

    print("\n--- DIAGNÓSTICO API AQUAIA ---")

    try:
        clave = st.secrets["OPENAI_API_KEY"]
        modelo = st.secrets.get(
            "OPENAI_MODEL",
            "gpt-4.1-mini"
        )

        if not isinstance(clave, str) or not clave.strip():
            print("ERROR: clave API vacía o inválida.")
            return

        print("Clave encontrada: SÍ")
        print("Modelo configurado:", modelo)

        # No mostramos ni almacenamos la clave.
        cliente = OpenAI(
            api_key=clave.strip(),
            timeout=20.0,
            max_retries=0
        )

        respuesta = cliente.responses.create(
            model=modelo,
            input="Responde solamente: conexión correcta",
            max_output_tokens=30,
            store=False
        )

        print("Conexión con OpenAI: CORRECTA")
        print("Respuesta:", respuesta.output_text)

    except AuthenticationError:
        print(
            "ERROR 401: OpenAI rechazó "
            "las credenciales."
        )
        print(
            "Revisa si la clave corresponde "
            "a un proyecto activo y es válida."
        )

    except PermissionDeniedError:
        print(
            "ERROR 403: el proyecto o la clave "
            "no tienen permiso para esta operación."
        )

    except RateLimitError:
        print(
            "ERROR 429: límite de uso o cuota."
        )

    except APIConnectionError:
        print(
            "ERROR: no se pudo establecer "
            "conexión con el servicio."
        )

    except APIStatusError as error:
        print("Error HTTP:", error.status_code)

    except Exception as error:
        print(
            "Otro error:",
            type(error).__name__
        )


if __name__ == "__main__":
    probar_conexion()
