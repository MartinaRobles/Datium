"""Ensayo manual del motor conversacional REAL.

No hace conexiones al importarse ni en modo --check.
--live exige bandera de entorno y confirmacion humana.
NO importar esta funcion en servidores web ni en WhatsApp.
"""
import argparse
import os
import sys

from modules.real_conversation_v2 import (
    ErrorMotorReal, MODELO_REAL, crear_motor_real_autorizado,
)

CONFIRMACION = "AUTORIZO CHAT REAL AQUAIA"
PREGUNTAS = (
    "Hola, ¿qué puedes hacer en esta demostración ficticia?",
    "¿Cuánto debo en mi cuenta ficticia?",
    "¿Cómo cambió mi consumo mensual ficticio?",
)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args(argv)

    print("AquaIA v2 - Conversacion con Responses API")
    print("Modelo previsto:", MODELO_REAL)
    print("Cliente de demostracion: 3 (sintetico)")
    print("Preguntas previstas:", len(PREGUNTAS))
    print("Maximo teorico: 9 solicitudes SDK (3 por turno)")
    print("No usar para clientes reales ni desde rutas publicas.")
    if not args.live:
        print("MODO REVISION: 0 solicitudes reales. OpenAI sin activar.")
        return 0

    if (
        os.getenv("AQUAIA_REAL_CHAT_ENABLED") != "YES"
        or os.getenv("AQUAIA_OPENAI_MODE") != "live"
    ):
        print("BLOQUEADO: habilitacion real no configurada.")
        return 1
    if not os.getenv("OPENAI_API_KEY", "").strip():
        print("BLOQUEADO: falta OPENAI_API_KEY.")
        return 1

    print("Una sesion de prueba puede consumir creditos.")
    print("Escribe exactamente:", CONFIRMACION)
    if input("Confirmacion: ").strip() != CONFIRMACION:
        print("Cancelado. Ninguna peticion realizada.")
        return 1

    try:
        motor = crear_motor_real_autorizado()
    except (ErrorMotorReal, ImportError):
        print("No se pudo crear el cliente real.")
        return 1
    try:
        for pregunta in PREGUNTAS:
            print("\nConsulta:", pregunta)
            print("AquaIA:", motor.procesar(pregunta))
        return 0
    finally:
        cerrar = getattr(motor.cliente_sdk, "close", None)
        if callable(cerrar):
            cerrar()


if __name__ == "__main__":
    sys.exit(main())
