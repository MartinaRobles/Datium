
import re
import unicodedata


AFIRMACIONES = {
    "si",
    "si por favor",
    "claro",
    "dale",
    "por supuesto",
    "adelante"
}



def normalizar_dialogo(texto):
    """
    Normaliza mensajes breves para comparar
    expresiones equivalentes.

    Convierte, por ejemplo:
    'Sí, por favor.' -> 'si por favor'
    """

    if not isinstance(texto, str):
        return ""

    texto = unicodedata.normalize(
        "NFD",
        texto.lower().strip()
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    # Sustituye signos de puntuación
    # por espacios, incluidas las comas.
    texto = re.sub(
        r"[^\w\s]",
        " ",
        texto
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()



def resolver_seguimiento(mensaje, contexto):
    """
    Traduce expresiones conocidas a frases
    que comprende el simulador.

    Solo puede interpretar seguimientos
    informativos de lectura.

    Nunca confirma ni registra reclamos.

    Devuelve:
        (mensaje_interpretado, uso_oferta)
    """

    texto = normalizar_dialogo(mensaje)

    if not isinstance(contexto, dict):
        return mensaje, False

    tema = contexto.get("ultimo_tema")
    oferta = contexto.get("oferta_pendiente")

    # Una afirmación breve solo tiene sentido
    # si existe una oferta informativa previa.
    if texto in AFIRMACIONES:

        if (
            tema == "consumo"
            and oferta == "promedio_diario"
            and contexto.get("v2_tool_borrador") is None
            and contexto.get("flujo_reclamo") is None
            and contexto.get("borrador_interfaz") is None
        ):
            return "promedio diario", True

        return mensaje, False

    # Formas equivalentes de consultar deuda.
    if any(frase in texto for frase in (
        "cuanto tengo pendiente",
        "cuanto tengo que pagar",
        "que monto tengo pendiente",
        "cuanto adeudo"
    )):
        return "cuanto debo", False

    # Formas equivalentes de consultar consumo.
    if any(frase in texto for frase in (
        "como estuvo mi uso de agua",
        "comparacion de agua",
        "comparar el agua utilizada"
    )):
        return "consumo mensual", False

    if any(frase in texto for frase in (
        "promedio por dia",
        "promedio al dia",
        "en promedio por dia"
    )):
        return "promedio diario", False

    if (
        tema == "consumo"
        and texto in (
            "y el total",
            "y el total del mes",
            "cuanto fue el total"
        )
    ):
        return "total mensual", False

    # Formas equivalentes de seguimiento.
    if any(frase in texto for frase in (
        "estado de mi solicitud",
        "como va mi solicitud",
        "en que estado esta mi solicitud"
    )):
        return "ultimo reclamo", False

    return mensaje, False
