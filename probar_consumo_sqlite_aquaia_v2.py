
from modules.aquaia_consumption_provider_v2 import (
    crear_proveedor_consumo_aquaia
)
from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)


# Usa una cuenta y dos meses completos
# identificados por el diagnóstico.
#
# Reemplaza estos valores antes de activar.
CUENTA_DEMO_ID = None
PERIODO_ANTERIOR = None
PERIODO_ACTUAL = None


def main():

    if (
        CUENTA_DEMO_ID is None
        or PERIODO_ANTERIOR is None
        or PERIODO_ACTUAL is None
    ):
        print(
            "Configura una cuenta ficticia "
            "y dos meses completos antes "
            "de ejecutar esta demostracion."
        )
        return

    proveedor = crear_proveedor_consumo_aquaia(
        cuenta_id=CUENTA_DEMO_ID,
        periodo_anterior=PERIODO_ANTERIOR,
        periodo_actual=PERIODO_ACTUAL
    )

    motor = MotorMulticanalSimulado(
        cliente_id=3,
        consumption_provider=proveedor
    )

    print("\nAQUAIA - CONSUMO SQLITE")

    for mensaje in (
        "¿Cómo cambió mi consumo mensual?",
        "¿Y el promedio diario?"
    ):

        print("\nCLIENTE:", mensaje)
        print("AQUAIA:", motor.procesar(mensaje))


if __name__ == "__main__":
    main()
