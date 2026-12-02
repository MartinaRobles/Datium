
import unicodedata


METRICAS_PERMITIDAS = (
    "comparacion_general",
    "total_mensual",
    "promedio_diario"
)


def normalizar_memoria(texto):
    """
    Convierte el texto a minúsculas
    y elimina diferencias de acentuación.
    """

    if not isinstance(texto, str):
        return ""

    texto = unicodedata.normalize(
        "NFD",
        texto.lower().strip()
    )

    return "".join(
        letra for letra in texto
        if unicodedata.category(letra) != "Mn"
    )


def registrar_foco_consumo(
    contexto,
    periodo="mes",
    metrica="comparacion_general"
):
    """
    Guarda únicamente el tema de la consulta.

    No almacena cifras, mensajes personales
    ni resultados de herramientas.
    """

    if not isinstance(contexto, dict):
        raise ValueError("Contexto inválido.")

    if periodo != "mes":
        raise ValueError("Período no permitido.")

    if metrica not in METRICAS_PERMITIDAS:
        raise ValueError("Métrica no permitida.")

    contexto["ultimo_tema"] = "consumo"

    contexto["ultima_comparacion_consumo"] = {
        "tipo": periodo,
        "metrica": metrica
    }


def interpretar_seguimiento_consumo(
    mensaje,
    contexto
):
    """
    Interpreta referencias breves a una
    comparación mensual anterior.

    Retorna una intención o None.
    """

    if not isinstance(contexto, dict):
        return None

    # No reutilizar información del consumo
    # si el tema activo cambió.
    if contexto.get("ultimo_tema") != "consumo":
        return None

    memoria = contexto.get(
        "ultima_comparacion_consumo"
    )

    if not isinstance(memoria, dict):
        return None

    if memoria.get("tipo") != "mes":
        return None

    texto = normalizar_memoria(mensaje)

    if any(frase in texto for frase in (
        "te contradices",
        "antes dijiste",
        "me dijiste que",
        "no te estas contradiciendo"
    )):
        return "contradiccion"

    if any(frase in texto for frase in (
        "por que cambio",
        "por que aumento",
        "por que disminuyo",
        "por que bajo",
        "a que se debe",
        "explicame el cambio"
    )):
        return "explicacion"

    if any(frase in texto for frase in (
        "promedio diario",
        "consumo diario promedio",
        "promedio por dia",
        "litros por dia"
    )):
        return "promedio_diario"

    if any(frase in texto for frase in (
        "total mensual",
        "total del mes",
        "litros del mes"
    )):
        return "total_mensual"

    return None
