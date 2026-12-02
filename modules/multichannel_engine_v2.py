
import json

from modules.fake_multiturn_model_v2 import (
    ModeloMultiturnoSimulado
)
from modules.unified_tools_v2 import (
    ejecutar_herramienta_unificada,
    HERRAMIENTAS_UNIFICADAS_V2
)
from modules.session_security_v2 import (
    validar_cliente_sesion,
    ErrorSeguridadSesion
)


class MotorMulticanalSimulado:

    def __init__(
    self,
    cliente_id,
    contexto=None,
    consumption_provider=None,
    read_provider=None
    ):

        self.cliente_id = cliente_id

        self.consumption_provider = consumption_provider
        self.read_provider = read_provider

        self.contexto = (
            contexto if contexto is not None
            else {}
        )

        self.modelo = ModeloMultiturnoSimulado()
        self.historial = []

        # Registro resumido para la demostración.
        # Nunca guarda argumentos ni respuestas completas.
        self.eventos_herramientas = []

        # Debe vincularse al cliente de prueba
        # antes de atender mensajes.
        validar_cliente_sesion(
            self.contexto,
            self.cliente_id
        )

        self.contexto.setdefault(
            "ultimo_tema", None
        )

        self.contexto.setdefault(
            "metrica_solicitada", "general"
        )

        self.contexto.setdefault(
            "numero_turno", 0
        )

    def procesar(self, mensaje):

        try:
            validar_cliente_sesion(
                self.contexto,
                self.cliente_id
            )
        except ErrorSeguridadSesion:
            return (
                "No puedo verificar esta sesión."
            )

        if not isinstance(mensaje, str):
            return "Mensaje inválido."

        mensaje = mensaje.strip()

        if not mensaje:
            return "¿Qué necesitas consultar? 💧"

        if len(mensaje) > 2000:
            return "¿Puedes resumir tu mensaje?"

        self.contexto["numero_turno"] += 1

        entrada = [{
            "role": "user",
            "content": mensaje
        }]

        # Máximo tres ciclos por turno.
        for _ in range(3):

            respuesta = self.modelo.responder(
                entrada,
                self.contexto
            )

            salida = respuesta.get("output", [])

            llamadas = [
                item for item in salida
                if item.get("type") == "function_call"
            ]

            if not llamadas:
                texto = respuesta.get(
                    "output_text", ""
                )

                if not isinstance(texto, str):
                    texto = ""

                if not texto:
                    texto = (
                        "No pude preparar una respuesta."
                    )

                self.historial.append({
                    "role": "user",
                    "content": mensaje
                })

                self.historial.append({
                    "role": "assistant",
                    "content": texto
                })

                # Mantener solo mensajes recientes.
                self.historial = self.historial[-20:]

                return texto

            # El simulador actual produce
            # una llamada por ciclo.
            if len(llamadas) != 1:
                return (
                    "No pude validar las llamadas "
                    "a herramientas."
                )

            llamada = llamadas[0]

            nombre = llamada.get("name")
            argumentos = llamada.get(
                "arguments", "{}"
            )

            call_id = (
                f"turno_{self.contexto['numero_turno']}"
                f"_{len(entrada)}"
            )

            # El call_id se crea en Python.
            # No se registra ninguna solicitud.
            entrada.append({
                "type": "function_call",
                "name": nombre,
                "arguments": argumentos,
                "call_id": call_id
            })

            resultado = ejecutar_herramienta_unificada(
                nombre=nombre,
                argumentos=argumentos,
                contexto=self.contexto,
                cliente_id=self.cliente_id,
                consumption_provider=(
                    self.consumption_provider
                    ),
                    read_provider=self.read_provider
            )


            # Guardar exclusivamente metadatos
            # seguros de la ejecución.
            try:
                datos_resultado = json.loads(resultado)

                fue_correcta = (
                    isinstance(datos_resultado, dict)
                    and datos_resultado.get("ok") is True
                )

            except (ValueError, TypeError):
                fue_correcta = False

            self.eventos_herramientas.append({
                "herramienta": (
                    nombre
                    if isinstance(nombre, str)
                    and nombre in (
                        "consultar_deuda",
                        "consultar_ultimo_reclamo",
                        "consultar_comparacion_consumo",
                        "preparar_borrador_reclamo",
                        "consultar_borrador_reclamo"
                    )
                    else "herramienta_no_autorizada"
                ),
                "resultado": (
                    "correcto"
                    if fue_correcta
                    else "rechazado_o_error"
                )
            })

            # Limitar la cantidad de eventos.
            self.eventos_herramientas = (
                self.eventos_herramientas[-20:]
            )

            entrada.append({
                "type": "function_call_output",
                "call_id": call_id,
                "output": resultado
            })

        return (
            "No pude completar el ciclo "
            "de herramientas."
        )
