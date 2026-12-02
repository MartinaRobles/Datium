
class ConexionOpenAIDesactivada(RuntimeError):
    pass


class OpenAIGatewayV2:
    """
    Puerta de conexión para AquaIA.

    Modos permitidos:
      - disabled: bloquea todas las llamadas.
      - mock: utiliza exclusivamente un cliente
              simulado proporcionado por Python.

    No existe modo live en esta versión.
    """

    def __init__(self, modo="disabled", cliente_mock=None):

        if modo not in ("disabled", "mock"):
            raise ValueError(
                "Modo de conexión no autorizado."
            )

        if modo == "mock" and cliente_mock is None:
            raise ValueError(
                "El modo mock requiere un cliente simulado."
            )

        self.modo = modo
        self.cliente_mock = cliente_mock

    def crear_respuesta(self, solicitud):

        if self.modo == "disabled":
            raise ConexionOpenAIDesactivada(
                "OpenAI está desactivado. "
                "No se enviaron solicitudes."
            )

        if not isinstance(solicitud, dict):
            raise ValueError("Solicitud inválida.")

        # Solamente se permite el formato
        # de simulación. No se aceptan otros
        # parámetros de conexión aquí.
        permitidos = {
            "model",
            "instructions",
            "input",
            "tools",
            "store"
        }

        if set(solicitud) != permitidos:
            raise ValueError(
                "Campos de solicitud no permitidos."
            )

        if solicitud["store"] is not False:
            raise ValueError(
                "La simulación exige store=False."
            )

        # cliente_mock debe ser un objeto
        # construido específicamente para pruebas.
        return self.cliente_mock.responses.create(
            **solicitud
        )
