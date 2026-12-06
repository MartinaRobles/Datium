
import re
import unicodedata


def normalizar_evidencia(texto):
    if not isinstance(texto, str):
        return ""

    texto = unicodedata.normalize(
        "NFD",
        texto.lower()
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return re.sub(r"\s+", " ", texto).strip()


def detectar_consulta_privada(mensaje):
    """
    Clasifica solicitudes que requieren
    herramientas autorizadas.

    Devuelve un tipo de consulta o None.
    """

    texto = normalizar_evidencia(mensaje)

    patrones = (
        (
            "facturacion",
            r"\b(debo|deuda|factura|facturacion|"
            r"saldo|pagar|adeudo|cobro|pendiente)\b"
        ),
        (
            "consumo",
            r"\b(consumo|litros|medidor|"
            r"promedio diario|promedio por dia|"
            r"agua utilizada|total mensual)\b"
        ),
        (
            "solicitudes",
            r"\b(reclamo|reclamos|solicitud|"
            r"solicitudes|caso|ticket)\b"
        )
    )

    for nombre, patron in patrones:
        if re.search(patron, texto):
            return nombre

    return None


def detectar_afirmacion_privada(texto):
    """
    Detecta algunas afirmaciones que
    no deberian aparecer sin evidencia.

    Es una defensa complementaria,
    no un clasificador semantico completo.
    """

    texto = normalizar_evidencia(texto)

    patrones = (
        # Montos monetarios.
        r"\$\s*\d",
        r"\b\d[\d.,]*\s*clp\b",

        # Cifras de consumo.
        r"\b\d[\d.,]*\s*(?:litros|"
        r"l/dia|m3)\b",

        # Identificadores operacionales.
        r"\b(?:reclamo|solicitud|caso)"
        r"\s*#\s*\d+\b",

        # Afirmaciones de registro.
        r"\b(?:tu|su)\s+"
        r"(?:reclamo|solicitud)"
        r".{0,60}\b(?:fue|ha sido|esta)"
        r"\s+(?:registrad[oa]|guardad[oa]|"
        r"cread[oa]|resuelt[oa])\b",

        # Estado de una solicitud.
        r"\b(?:tu|su)\s+"
        r"(?:reclamo|solicitud)"
        r".{0,60}\besta\s+"
        r"(?:pendiente|resuelt[oa]|"
        r"en revision|recibid[oa])\b"
    )

    return any(
        re.search(patron, texto) is not None
        for patron in patrones
    )


RESPUESTAS_SIN_EVIDENCIA = {
    "facturacion": (
        "No tengo una consulta autorizada "
        "que confirme tu deuda o facturación. "
        "Necesito verificar esos datos antes "
        "de informar un monto."
    ),
    "consumo": (
        "No tengo una consulta autorizada "
        "que confirme tu consumo. "
        "Necesito obtener los registros "
        "verificados antes de informar cifras."
    ),
    "solicitudes": (
        "No tengo una consulta autorizada "
        "que confirme el estado o registro "
        "de una solicitud. "
        "Necesito verificarlo en el backend."
    ),
    "general": (
        "No tengo evidencia suficiente para "
        "confirmar esa información privada. "
        "Debo verificarla antes de responder."
    )
}


def controlar_respuesta_sin_evidencia(
    mensaje_usuario,
    texto_modelo
):
    """
    Controla respuestas cuando NO hubo
    resultados de herramientas autorizadas.

    Nunca consulta SQLite.
    Nunca utiliza OpenAI.
    Nunca registra solicitudes.

    Devuelve metadatos seguros y
    la respuesta que puede mostrarse.
    """

    tipo = detectar_consulta_privada(
        mensaje_usuario
    )

    if tipo is not None:
        return {
            "permitida": False,
            "motivo": "consulta_sin_evidencia",
            "respuesta": (
                RESPUESTAS_SIN_EVIDENCIA[tipo]
            )
        }

    if (
        not isinstance(texto_modelo, str)
        or not texto_modelo.strip()
    ):
        return {
            "permitida": False,
            "motivo": "respuesta_invalida",
            "respuesta": (
                "No pude verificar esta respuesta."
            )
        }

    if detectar_afirmacion_privada(
        texto_modelo
    ):
        return {
            "permitida": False,
            "motivo": "afirmacion_sin_evidencia",
            "respuesta": (
                RESPUESTAS_SIN_EVIDENCIA["general"]
            )
        }

    return {
        "permitida": True,
        "motivo": "informacion_general",
        "respuesta": texto_modelo
    }
