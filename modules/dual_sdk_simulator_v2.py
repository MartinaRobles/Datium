
import json
import unicodedata

from types import SimpleNamespace
from unittest.mock import Mock


HERRAMIENTAS_LECTURA = {
    "consultar_deuda",
    "consultar_comparacion_consumo",
    "consultar_ultimo_reclamo"
}


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD", texto.lower()
    )
    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


def mensaje_final(texto):
    return SimpleNamespace(
        output=[],
        output_text=texto
    )


def llamadas_herramientas(nombres):
    return SimpleNamespace(
        output=[
            {
                "type": "function_call",
                "name": nombre,
                "arguments": "{}",
                "call_id": f"dual_{indice}"
            }
            for indice, nombre in enumerate(
                nombres, start=1
            )
        ],
        output_text=""
    )


def resumir_resultados(resultados):
    """
    Solo muestra valores previamente
    aprobados por herramientas de lectura.

    Nunca devuelve el JSON completo.
    """
    partes = []

    for item in resultados:
        try:
            datos = json.loads(item["output"])
        except (ValueError, TypeError, KeyError):
            partes.append(
                "No pude interpretar una consulta."
            )
            continue

        if datos.get("ok") is not True:
            partes.append(
                "Una consulta no pudo completarse."
            )
            continue

        nombre = datos.get("herramienta")
        detalle = datos.get("datos", {})

        if not isinstance(detalle, dict):
            detalle = {}

        if nombre == "consultar_deuda":
            monto = detalle.get(
                "monto_pendiente_clp"
            )

            if (
                type(monto) in (int, float)
                and 0 <= monto <= 1000000000
            ):
                partes.append(
                    "Deuda ficticia: "
                    f"${monto:,.0f} CLP".replace(
                        ",", "."
                    )
                )
            else:
                partes.append(
                    "Se ejecutó la consulta de deuda "
                    "sintética."
                )

        elif nombre == (
            "consultar_comparacion_consumo"
        ):
            partes.append(
                "La herramienta de consumo "
                "devolvió información sintética "
                "autorizada. Para ver los valores "
                "y comparaciones detalladas, "
                "utiliza el motor offline."
            )

        elif nombre == "consultar_ultimo_reclamo":
            partes.append(
                "Se consultó el seguimiento "
                "ficticio. Para ver los detalles "
                "de la solicitud, utiliza "
                "el motor offline."
            )

    return "\n\n".join(partes) or (
        "No hay resultados disponibles."
    )


def crear_cliente_sdk_simulado():
    """
    Crea un Mock local.

    Sin SDK real.
    Sin conexión externa.
    Sin lecturas de SQLite.
    """
    cliente = Mock()

    def crear_respuesta(**solicitud):
        entrada = solicitud.get("input", [])

        resultados = [
            item for item in entrada
            if isinstance(item, dict)
            and item.get("type")
            == "function_call_output"
        ]

        if resultados:
            return mensaje_final(
                resumir_resultados(resultados)
            )

        usuarios = [
            item.get("content", "")
            for item in entrada
            if isinstance(item, dict)
            and item.get("role") == "user"
        ]

        texto = normalizar(
            str(usuarios[-1])
            if usuarios else ""
        )

        nombres = []

        if any(p in texto for p in (
            "debo", "deuda", "pendiente",
            "pagar"
        )):
            nombres.append("consultar_deuda")

        if any(p in texto for p in (
            "consumo", "promedio",
            "agua utilizada"
        )):
            nombres.append(
                "consultar_comparacion_consumo"
            )

        if any(p in texto for p in (
            "reclamo", "solicitud"
        )):
            nombres.append(
                "consultar_ultimo_reclamo"
            )

        nombres = [
            n for n in dict.fromkeys(nombres)
            if n in HERRAMIENTAS_LECTURA
        ]

        if nombres:
            return llamadas_herramientas(nombres)

        return mensaje_final(
            "Soy el simulador del protocolo "
            "OpenAI Responses API. Puedo "
            "consultar deuda, consumo y "
            "seguimiento ficticios. No "
            "utilizo un modelo de IA real."
        )

    cliente.responses.create.side_effect = (
        crear_respuesta
    )

    return cliente
