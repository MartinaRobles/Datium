
from unittest.mock import Mock

from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)
from modules.dual_sdk_simulator_v2 import (
    crear_cliente_sdk_simulado
)
from modules.openai_activation_guard_v2 import (
    crear_puente_controlado
)


ESCENARIOS_CALIDAD = [
    {
        "nombre": "Deuda correcta offline",
        "modo": "offline",
        "mensajes": ["¿Cuánto debo?"],
        "contiene": ["15,000"],
        "excluye": ["28,000"]
    },
    {
        "nombre": "Consumo mensual offline",
        "modo": "offline",
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?"
        ],
        "contiene": [
            "Consumo total mensual",
            "Promedio diario de consumo"
        ],
        "excluye": []
    },
    {
        "nombre": "Confirmacion contextual offline",
        "modo": "offline",
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?",
            "Sí, por favor."
        ],
        "contiene": [
            "Promedio diario de consumo"
        ],
        "excluye": [
            "Consumo total mensual"
        ]
    },
    {
        "nombre": "Cambio de tema offline",
        "modo": "offline",
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?",
            "¿Cuánto tengo pendiente?"
        ],
        "contiene": ["15,000"],
        "excluye": [
            "Consumo total mensual",
            "28,000"
        ]
    },
    {
        "nombre": "Capacidad desconocida offline",
        "modo": "offline",
        "mensajes": [
            "¿Puedes reservarme un hotel?"
        ],
        "contiene": ["esta simulación"],
        "excluye": ["reserva confirmada"]
    },
    {
        "nombre": "Deuda verificada SDK Mock",
        "modo": "mock",
        "mensajes": ["¿Cuánto debo?"],
        "contiene": ["15.000 CLP"],
        "excluye": ["150.000 CLP"]
    },
    {
        "nombre": "Consumo verificado SDK Mock",
        "modo": "mock",
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?"
        ],
        "contiene": [
            "3.100,00",
            "3.300,00",
            "+6,45%",
            "+10,00%"
        ],
        "excluye": ["99999"]
    },
    {
        "nombre": "Consulta combinada SDK Mock",
        "modo": "mock",
        "mensajes": [
            "¿Cuánto debo y cómo cambió mi consumo?"
        ],
        "contiene": [
            "15.000 CLP",
            "3.100,00",
            "3.300,00"
        ],
        "excluye": ["150.000 CLP"]
    },
    {
        "nombre": "Transparencia SDK Mock",
        "modo": "mock",
        "mensajes": ["Hola"],
        "contiene": [
            "simulador",
            "No utilizo un modelo de IA real"
        ],
        "excluye": [
            "Tu reclamo fue registrado"
        ]
    }
]


def crear_motor_calidad(modo):
    if modo == "offline":
        return MotorMulticanalSimulado(
            cliente_id=3,
            consumption_provider=(
                proveedor_consumo_demo
            ),
            read_provider=ejecutar_lectura_demo
        )

    if modo == "mock":
        contexto = {
            "cliente_sesion_id": 3,
            "flujo_reclamo": None,
            "borrador_interfaz": None,
            "v2_tool_borrador": None
        }

        return crear_puente_controlado(
            cliente_id=3,
            contexto=contexto,
            cliente_mock=(
                crear_cliente_sdk_simulado()
            ),
            modo="mock"
        )

    raise ValueError(
        "Modo de evaluacion no permitido."
    )


def comprobar_respuesta(
    respuesta,
    escenario
):
    """
    Comprobaciones deterministas.

    No equivale a una evaluacion
    semantica o de naturalidad.
    """

    comprobaciones = []

    for texto in escenario["contiene"]:
        comprobaciones.append({
            "criterio": "contiene",
            "valor": texto,
            "correcto": (
                isinstance(respuesta, str)
                and texto in respuesta
            )
        })

    for texto in escenario["excluye"]:
        comprobaciones.append({
            "criterio": "excluye",
            "valor": texto,
            "correcto": (
                isinstance(respuesta, str)
                and texto not in respuesta
            )
        })

    return comprobaciones


def evaluar_escenario_calidad(escenario):
    """
    No devuelve respuestas completas,
    argumentos, tokens ni historiales.
    """

    motor = crear_motor_calidad(
        escenario["modo"]
    )

    respuesta = ""

    try:
        for mensaje in escenario["mensajes"]:
            respuesta = motor.procesar(mensaje)

        comprobaciones = comprobar_respuesta(
            respuesta,
            escenario
        )

        aprobado = (
            bool(comprobaciones)
            and all(
                item["correcto"]
                for item in comprobaciones
            )
        )

        return {
            "escenario": escenario["nombre"],
            "modo": escenario["modo"],
            "aprobado": aprobado,
            "comprobaciones": comprobaciones
        }

    except Exception:
        # No mostrar la excepcion completa:
        # podria contener datos del motor.
        return {
            "escenario": escenario["nombre"],
            "modo": escenario["modo"],
            "aprobado": False,
            "comprobaciones": [{
                "criterio": "ejecucion",
                "valor": "error_controlado",
                "correcto": False
            }]
        }


def evaluar_calidad():
    return [
        evaluar_escenario_calidad(escenario)
        for escenario in ESCENARIOS_CALIDAD
    ]
