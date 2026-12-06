
import calendar
import math
import re

from modules.verified_responses_v2 import (
    ResultadoNoVerificable
)


def numero_valido(valor):
    return (
        type(valor) in (int, float)
        and math.isfinite(valor)
        and valor >= 0
        and valor <= 1_000_000_000
    )


def numero_positivo_entero(valor):
    return type(valor) is int and valor > 0


def dias_del_periodo(periodo):
    if (
        not isinstance(periodo, str)
        or re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", periodo)
        is None
    ):
        raise ResultadoNoVerificable(
            "Periodo mensual invalido."
        )

    anio, mes = map(int, periodo.split("-"))

    if anio < 2000 or anio > 2100:
        raise ResultadoNoVerificable(
            "Periodo fuera del rango permitido."
        )

    return calendar.monthrange(anio, mes)[1]


def validar_mes(mes):
    if not isinstance(mes, dict):
        raise ResultadoNoVerificable(
            "Datos mensuales invalidos."
        )

    periodo = mes.get("periodo")
    dias = mes.get("dias")
    total = mes.get("total_litros")
    promedio = mes.get("promedio_diario_litros")

    esperados = dias_del_periodo(periodo)

    if type(dias) is not int or dias != esperados:
        raise ResultadoNoVerificable(
            "Cantidad de dias inconsistente."
        )

    if not numero_valido(total):
        raise ResultadoNoVerificable(
            "Total mensual invalido."
        )

    if not numero_valido(promedio):
        raise ResultadoNoVerificable(
            "Promedio diario invalido."
        )

    calculado = total / dias

    if not math.isclose(
        promedio,
        calculado,
        rel_tol=0,
        abs_tol=0.011
    ):
        raise ResultadoNoVerificable(
            "Promedio no coincide con el total."
        )

    return {
        "periodo": periodo,
        "dias": dias,
        "total": float(total),
        "promedio": calculado
    }


def calcular_variacion(anterior, actual):
    if anterior == 0:
        # Por ahora rechazamos la variacion
        # porcentual cuando no existe una
        # base de comparacion distinta de cero.
        raise ResultadoNoVerificable(
            "Variacion sin base calculable."
        )

    return (
        (actual - anterior)
        / anterior
        * 100
    )


def validar_consumo_estructurado(
    metricas,
    cliente_id_esperado
):
    if not isinstance(metricas, dict):
        raise ResultadoNoVerificable(
            "Metricas no estructuradas."
        )

    if not numero_positivo_entero(
        cliente_id_esperado
    ):
        raise ResultadoNoVerificable(
            "Identidad no verificada."
        )

    if (
        type(metricas.get("cliente_id")) is not int
        or metricas["cliente_id"]
        != cliente_id_esperado
    ):
        raise ResultadoNoVerificable(
            "Datos de otro cliente."
        )

    anterior = validar_mes(
        metricas.get("anterior")
    )

    actual = validar_mes(
        metricas.get("actual")
    )

    if actual["periodo"] <= anterior["periodo"]:
        raise ResultadoNoVerificable(
            "Periodos en orden incorrecto."
        )

    variaciones = metricas.get("variaciones")

    if not isinstance(variaciones, dict):
        raise ResultadoNoVerificable(
            "Variaciones ausentes."
        )

    pct_total = calcular_variacion(
        anterior["total"],
        actual["total"]
    )

    pct_promedio = calcular_variacion(
        anterior["promedio"],
        actual["promedio"]
    )

    declarado_total = variaciones.get(
        "total_mensual_pct"
    )

    declarado_promedio = variaciones.get(
        "promedio_diario_pct"
    )

    for declarado, calculado in (
        (declarado_total, pct_total),
        (declarado_promedio, pct_promedio)
    ):
        if (
            type(declarado) not in (int, float)
            or not math.isfinite(declarado)
            or not math.isclose(
                declarado,
                calculado,
                rel_tol=0,
                abs_tol=0.051
            )
        ):
            raise ResultadoNoVerificable(
                "Variacion porcentual inconsistente."
            )

    return {
        "anterior": anterior,
        "actual": actual,
        "variacion_total": pct_total,
        "variacion_promedio": pct_promedio
    }


def formato_litros(valor):
    return (
        f"{valor:,.2f}"
        .replace(",", "_")
        .replace(".", ",")
        .replace("_", ".")
    )


def formato_porcentaje(valor):
    texto = formato_litros(valor)
    return ("+" if valor > 0 else "") + texto + "%"


def redactar_consumo_verificado(
    metricas,
    cliente_id_esperado
):
    datos = validar_consumo_estructurado(
        metricas,
        cliente_id_esperado
    )

    anterior = datos["anterior"]
    actual = datos["actual"]

    return (
        "💧 Comparación de consumo ficticio verificada\n\n"
        f"Período {anterior['periodo']}:\n"
        f"• Total: {formato_litros(anterior['total'])} litros\n"
        f"• Promedio diario: "
        f"{formato_litros(anterior['promedio'])} litros/día\n\n"
        f"Período {actual['periodo']}:\n"
        f"• Total: {formato_litros(actual['total'])} litros\n"
        f"• Promedio diario: "
        f"{formato_litros(actual['promedio'])} litros/día\n\n"
        "Variación del total mensual: "
        f"{formato_porcentaje(datos['variacion_total'])}\n"
        "Variación del promedio diario: "
        f"{formato_porcentaje(datos['variacion_promedio'])}"
    )
