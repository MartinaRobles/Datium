
from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)


def main():

    motor = MotorMulticanalSimulado(
        cliente_id=3
    )

    mensajes = [
        "¿Cuánto debo?",
        "¿Cómo cambió mi consumo mensual?",
        "¿Y el promedio diario?",
        "¿Cómo va mi último reclamo?"
    ]

    print("\n=== AQUAIA MULTICANAL V2 ===")
    print("Simulación local, sin OpenAI.\n")

    for mensaje in mensajes:

        print("CLIENTE:", mensaje)

        respuesta = motor.procesar(mensaje)

        print("AQUAIA:", respuesta)
        print("-" * 45)

    print("\nMemoria del motor:")
    print("Tema:", motor.contexto["ultimo_tema"])
    print(
        "Turnos procesados:",
        motor.contexto["numero_turno"]
    )

    print(
        "Mensajes en historial:",
        len(motor.historial)
    )


if __name__ == "__main__":
    main()
