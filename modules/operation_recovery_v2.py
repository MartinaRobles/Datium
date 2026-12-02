
from uuid import UUID

from modules.secure_complaints_v2 import (
    consultar_operacion
)


def token_valido(token):
    """
    Comprueba que sea un UUID versión 4.
    """

    if not isinstance(token, str):
        return False

    try:
        uuid = UUID(token)
        return uuid.version == 4 and str(uuid) == token
    except ValueError:
        return False


def recuperar_estado_operacion(
    cliente_id,
    contexto,
    borrador
):
    """
    Consulta el resultado de un registro.

    No crea, modifica ni elimina solicitudes.
    """

    if not isinstance(contexto, dict):
        return {
            "estado": "no_verificable",
            "motivo": "contexto_invalido"
        }

    # El contexto debe corresponder al
    # cliente ficticio de la sesión.
    if (
        type(cliente_id) is not int
        or cliente_id <= 0
        or contexto.get("cliente_sesion_id") != cliente_id
    ):
        return {
            "estado": "no_verificable",
            "motivo": "sesion_no_autorizada"
        }

    if not isinstance(borrador, dict):
        return {
            "estado": "no_verificable",
            "motivo": "borrador_invalido"
        }

    token = borrador.get("token")

    if not token_valido(token):
        return {
            "estado": "no_verificable",
            "motivo": "token_invalido"
        }

    # Esta función permite verificar operaciones,
    # no cambiar borradores en preparación.
    if borrador.get("estado") not in (
        "confirmado_sin_guardar",
        "registrado"
    ):
        return {
            "estado": "no_verificable",
            "motivo": "estado_no_permitido"
        }

    try:
        resultado = consultar_operacion(
            cliente_id,
            token
        )

    except Exception:
        return {
            "estado": "no_verificable",
            "motivo": "consulta_fallida"
        }

    if resultado is None:
        return {
            "estado": "no_encontrada",
            "solicitud_id": None
        }

    return {
        "estado": "registrada",
        "solicitud_id": resultado["solicitud_id"]
    }
