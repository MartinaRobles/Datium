
from modules.multichannel_engine_v2 import (
    MotorMulticanalSimulado
)
from modules.demo_consumption_provider_v2 import (
    proveedor_consumo_demo
)
from modules.demo_read_tools_v2 import (
    ejecutar_lectura_demo
)


ESCENARIOS_DEMO = [
    {
        "nombre": "Facturacion cliente 03",
        "cliente_id": 3,
        "mensajes": [
            "¿Cuánto debo?"
        ],
        "contiene": [
            "15,000"
        ],
        "no_contiene": [
            "28,000"
        ]
    },
    {
        "nombre": "Seguimiento consumo multiturno",
        "cliente_id": 3,
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?",
            "¿Y el promedio diario?"
        ],
        "contiene": [
            "Promedio diario de consumo",
            "110.00"
        ],
        "no_contiene": [
            "Consumo total mensual",
            "3300 litros"
        ]
    },
    {
        "nombre": "Facturacion cliente 08",
        "cliente_id": 8,
        "mensajes": [
            "¿Cuánto debo?"
        ],
        "contiene": [
            "28,000"
        ],
        "no_contiene": [
            "15,000"
        ]
    },
    {
        "nombre": "Seguimiento de solicitud",
        "cliente_id": 3,
        "mensajes": [
            "¿Cómo va mi último reclamo?"
        ],
        "contiene": [
            "#1003",
            "recibida"
        ],
        "no_contiene": [
            "#1008"
        ]
    }
]


def crear_motor_evaluacion(cliente_id):
    return MotorMulticanalSimulado(
        cliente_id=cliente_id,
        consumption_provider=proveedor_consumo_demo,
        read_provider=ejecutar_lectura_demo
    )


def evaluar_escenario(escenario):
    """
    Crea una sesión independiente
    y evalúa exclusivamente su última
    respuesta.

    No utiliza OpenAI ni SQLite.
    """

    motor = crear_motor_evaluacion(
        escenario["cliente_id"]
    )

    respuesta = ""

    for mensaje in escenario["mensajes"]:
        respuesta = motor.procesar(mensaje)

    comprobaciones = []

    for texto in escenario["contiene"]:
        comprobaciones.append({
            "tipo": "debe_contener",
            "texto": texto,
            "correcto": texto in respuesta
        })

    for texto in escenario["no_contiene"]:
        comprobaciones.append({
            "tipo": "no_debe_contener",
            "texto": texto,
            "correcto": texto not in respuesta
        })

    return {
        "escenario": escenario["nombre"],
        "correcto": all(
            c["correcto"]
            for c in comprobaciones
        ),
        "comprobaciones": comprobaciones
    }


def evaluar_todos():
    return [
        evaluar_escenario(escenario)
        for escenario in ESCENARIOS_DEMO
    ]

# Nuevos escenarios independientes.
# Conservamos los cuatro anteriores
# y sus pruebas existentes.

ESCENARIOS_AMPLIADOS = [
    {
        "nombre": "Cambio de consumo a facturacion",
        "cliente_id": 3,
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?",
            "¿Cuánto debo?"
        ],
        "contiene": [
            "15,000"
        ],
        "no_contiene": [
            "28,000",
            "Consumo total mensual"
        ]
    },
    {
        "nombre": "Seguimiento de total mensual",
        "cliente_id": 3,
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?",
            "¿Y el total mensual?"
        ],
        "contiene": [
            "Consumo total mensual",
            "3300 litros"
        ],
        "no_contiene": [
            "Promedio diario de consumo"
        ]
    },
    {
        "nombre": "Consumo de cliente 08",
        "cliente_id": 8,
        "mensajes": [
            "¿Cómo cambió mi consumo mensual?",
            "¿Y el promedio diario?"
        ],
        "contiene": [
            "Promedio diario de consumo",
            "150.00"
        ],
        "no_contiene": [
            "110.00",
            "Consumo total mensual"
        ]
    },
    {
        "nombre": "Consulta fuera de capacidades",
        "cliente_id": 3,
        "mensajes": [
            "¿Puedes reservarme un hotel?"
        ],
        "contiene": [
            "esta simulación"
        ],
        "no_contiene": [
            "registrado correctamente",
            "reserva confirmada"
        ]
    },
    {
        "nombre": "Preparacion de borrador ficticio",
        "cliente_id": 3,
        "mensajes": [
            "simular borrador"
        ],
        "contiene": [
            "borrador",
            "no se ha registrado"
        ],
        "no_contiene": [
            "Tu reclamo fue registrado correctamente",
            "número de solicitud"
        ]
    }
]


def evaluar_ampliados():
    return [
        evaluar_escenario(escenario)
        for escenario in ESCENARIOS_AMPLIADOS
    ]


def evaluar_suite_completa():
    return evaluar_todos() + evaluar_ampliados()
