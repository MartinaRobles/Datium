
import os

from types import SimpleNamespace


class PruebaRealDesactivada(RuntimeError):
    pass


PREGUNTA_FICTICIA = (
    "Hola. Soy un cliente ficticio. "
    "¿Qué consultas puede atender AquaIA?"
)

INSTRUCCIONES = (
    "Eres AquaIA, un asistente de "
    "demostracion para una empresa "
    "sanitaria ficticia de Chile. "
    "Responde de forma clara y amable. "
    "No inventes saldos, consumos, "
    "estados de reclamos ni registros. "
    "Explica que los datos son ficticios "
    "y que esta es una demostracion."
)


def estado_preparacion():
    """
    No devuelve ni imprime la clave.
    Solo comprueba si existe.
    """

    presente = bool(
        os.environ.get(
            "OPENAI_API_KEY", ""
        ).strip()
    )

    return {
        "clave_configurada": presente,
        "conexion_real_habilitada": False,
        "modo": "mock",
        "datos": "sinteticos",
        "max_solicitudes_reales": 0
    }


def crear_solicitud_ficticia():
    """
    Prepara un mensaje para Responses API.

    No lo envia.
    No incluye credenciales.
    No incluye herramientas de escritura.
    """

    return {
        "model": "gpt-4.1-mini",
        "instructions": INSTRUCCIONES,
        "input": [{
            "role": "user",
            "content": PREGUNTA_FICTICIA
        }],
        "tools": [],
        "store": False
    }


class SimuladorPreflight:

    def __init__(self):
        self.llamadas = []
        self.responses = self

    def create(self, **solicitud):
        """
        Simula responses.create.

        Nunca importa el SDK real.
        Nunca realiza solicitudes HTTP.
        """

        self.llamadas.append({
            "store": solicitud.get("store"),
            "cantidad_herramientas": len(
                solicitud.get("tools", [])
            ),
            "cantidad_mensajes": len(
                solicitud.get("input", [])
            )
        })

        return SimpleNamespace(
            status="completed",
            output=[],
            output_text=(
                "¡Hola! Soy AquaIA, un asistente "
                "de demostración. Puedo orientarte "
                "sobre facturación, consumo de agua "
                "y solicitudes ficticias. "
                "No tengo acceso a cuentas reales."
            )
        )


def ejecutar_preflight(
    modo="mock",
    cliente=None
):
    """
    Solo admite nuestro simulador local.

    El modo live esta prohibido incluso
    si existe una API key en Windows.
    """

    if modo != "mock":
        raise PruebaRealDesactivada(
            "La conexion real sigue desactivada."
        )

    if cliente is None:
        cliente = SimuladorPreflight()

    if type(cliente) is not SimuladorPreflight:
        raise PruebaRealDesactivada(
            "Solo se admite el simulador local."
        )

    solicitud = crear_solicitud_ficticia()

    respuesta = cliente.responses.create(
        **solicitud
    )

    if (
        respuesta.status != "completed"
        or not isinstance(
            respuesta.output_text, str
        )
        or not respuesta.output_text.strip()
    ):
        raise PruebaRealDesactivada(
            "Resultado simulado invalido."
        )

    return {
        "modo": "mock",
        "respuesta": respuesta.output_text,
        "llamadas_simuladas": len(
            cliente.llamadas
        ),
        "llamadas_reales": 0
    }
