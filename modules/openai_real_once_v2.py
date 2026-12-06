
import os
import threading


class PruebaRealNoAutorizada(RuntimeError):
    pass


MODELO = "gpt-5.4-mini"
MAX_TOKENS = 200

FRASE_AUTORIZACION = (
    "AUTORIZO UNA LLAMADA REAL DE AQUAIA"
)

PREGUNTA = (
    "Hola. Soy un usuario ficticio que "
    "esta probando AquaIA, un asistente "
    "para una empresa sanitaria chilena. "
    "Explica amablemente que consultas "
    "puedes ayudar a resolver. "
    "No inventes datos de clientes."
)

INSTRUCCIONES = (
    "Eres AquaIA, asistente de demostracion "
    "de una empresa sanitaria ficticia. "
    "Responde en espanol de Chile, con tono "
    "claro y cercano. No afirmes que tienes "
    "acceso a cuentas reales. No inventes "
    "montos, consumos ni estados de reclamos. "
    "No confirmes operaciones."
)


def construir_solicitud():
    return {
        "model": MODELO,
        "instructions": INSTRUCCIONES,
        "input": [{
            "role": "user",
            "content": PREGUNTA
        }],
        "tools": [],
        "store": False,
        "max_output_tokens": MAX_TOKENS
    }


class EjecutorUnaLlamada:

    def __init__(self):
        self._lock = threading.Lock()
        self._intento_realizado = False

    def preparar(self):
        """
        Solo inspecciona la configuracion.
        Nunca importa OpenAI ni usa la clave.
        """
        solicitud = construir_solicitud()

        return {
            "modelo": solicitud["model"],
            "store": solicitud["store"],
            "herramientas": len(
                solicitud["tools"]
            ),
            "max_output_tokens": (
                solicitud["max_output_tokens"]
            ),
            "ejecucion_real_habilitada": False
        }

    def ejecutar(
        self,
        autorizacion,
        client_factory=None
    ):
        """
        Una sola invocacion por instancia.

        Requiere dos condiciones:
        - Variable de entorno habilitada.
        - Frase de autorizacion exacta.

        client_factory permite pruebas
        unitarias sin usar Internet.
        """

        if (
            os.environ.get(
                "AQUAIA_ENABLE_REAL_TEST"
            ) != "YES"
        ):
            raise PruebaRealNoAutorizada(
                "La prueba real esta desactivada."
            )

        if autorizacion != FRASE_AUTORIZACION:
            raise PruebaRealNoAutorizada(
                "Falta autorizacion explicita."
            )

        clave = os.environ.get(
            "OPENAI_API_KEY", ""
        ).strip()

        if not clave:
            raise PruebaRealNoAutorizada(
                "No hay clave API configurada."
            )

        with self._lock:
            if self._intento_realizado:
                raise PruebaRealNoAutorizada(
                    "Esta instancia ya realizo "
                    "un intento."
                )

            # Consumir el permiso ANTES
            # de construir el cliente.
            # Un fallo no provoca reintento.
            self._intento_realizado = True

        solicitud = construir_solicitud()

        if (
            solicitud["tools"] != []
            or solicitud["store"] is not False
            or solicitud["model"] != MODELO
            or solicitud["max_output_tokens"]
            != MAX_TOKENS
        ):
            raise PruebaRealNoAutorizada(
                "Configuracion no autorizada."
            )

        if client_factory is None:
            # Importacion diferida:
            # no se ejecuta durante preparar().
            from openai import OpenAI
            client_factory = OpenAI

        cliente = None

        try:
            cliente = client_factory(
                api_key=clave,
                base_url=(
                    "https://api.openai.com/v1"
                ),
                max_retries=0,
                timeout=10.0
            )

            # Un unico intento de solicitud.
            respuesta = (
                cliente.responses.create(
                    **solicitud
                )
            )

            if getattr(
                respuesta, "status", None
            ) != "completed":
                return {
                    "correcto": False,
                    "motivo": (
                        "respuesta_incompleta"
                    ),
                    "texto": None
                }

            texto = getattr(
                respuesta, "output_text", None
            )

            if (
                not isinstance(texto, str)
                or not texto.strip()
            ):
                return {
                    "correcto": False,
                    "motivo": (
                        "respuesta_sin_texto"
                    ),
                    "texto": None
                }

            return {
                "correcto": True,
                "motivo": "completada",
                "texto": texto
            }

        except Exception as error:
            # No mostrar excepciones completas
            # porque pueden contener detalles
            # internos de la solicitud.
            codigo = getattr(
                error, "status_code", None
            )

            if codigo in (401, 403):
                motivo = "autenticacion_o_permisos"
            elif codigo == 429:
                motivo = "limite_o_cuota"
            elif codigo in (500, 502, 503, 504):
                motivo = "servicio_no_disponible"
            else:
                motivo = "error_de_conexion_o_sdk"

            return {
                "correcto": False,
                "motivo": motivo,
                "texto": None
            }

        finally:
            if cliente is not None:
                cerrar = getattr(
                    cliente, "close", None
                )

                if callable(cerrar):
                    try:
                        cerrar()
                    except Exception:
                        pass
