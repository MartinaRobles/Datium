
import math
import calendar
from datetime import date


def fechas_del_mes(periodo):
    """
    periodo: 'AAAA-MM'
    Devuelve las fechas esperadas del mes.
    """
    try:
        anio_texto, mes_texto = periodo.split("-")

        if (
            len(anio_texto) != 4
            or len(mes_texto) != 2
        ):
            raise ValueError

        anio = int(anio_texto)
        mes = int(mes_texto)

        cantidad = calendar.monthrange(
            anio, mes
        )[1]

        return {
            date(anio, mes, dia).isoformat()
            for dia in range(1, cantidad + 1)
        }

    except (ValueError, TypeError, AttributeError):
        raise ValueError("Periodo invalido.")


def resumir_mes(lecturas, periodo, cliente_id):
    """
    lecturas:
    [
        {
            "cliente_id": 3,
            "fecha": "2026-11-01",
            "litros": 110
        }
    ]

    Una lectura agregada por cada día.
    Requiere un mes completo para comparar
    promedios de forma consistente.
    """

    esperadas = fechas_del_mes(periodo)
    valores = {}

    for lectura in lecturas:

        if not isinstance(lectura, dict):
            raise ValueError("Lectura invalida.")

        # Validar aislamiento incluso antes
        # de filtrar por mes.
        if lectura.get("cliente_id") != cliente_id:
            raise ValueError(
                "Lecturas de otro cliente."
            )

        fecha = lectura.get("fecha")
        litros = lectura.get("litros")

        if not isinstance(fecha, str):
            raise ValueError("Fecha invalida.")

        try:
            if date.fromisoformat(fecha).isoformat() != fecha:
                raise ValueError
        except ValueError:
            raise ValueError("Fecha invalida.")
 
        if (
            type(litros) not in (int, float)
            or not math.isfinite(litros)
            or litros < 0
        ):
            raise ValueError(
                "Cantidad de litros invalida."
            )


        if fecha in esperadas:
            if fecha in valores:
                raise ValueError(
                    "Lectura diaria duplicada."
                )

            valores[fecha] = litros

    if set(valores) != esperadas:
        raise ValueError(
            "El mes no tiene cobertura diaria "
            "completa. No se calculara "
            "una comparacion definitiva."
        )

    total = math.fsum(valores.values())
    dias = len(esperadas)

    return {
        "periodo": periodo,
        "dias": dias,
        "total_litros": round(total, 2),
        "promedio_diario_litros": round(
            total / dias, 2
        )
    }


def variacion_porcentual(anterior, actual):
    if anterior == 0:
        return None

    return round(
        (actual - anterior) / anterior * 100,
        2
    )


def calcular_comparacion_estructurada(
    lecturas,
    cliente_id,
    periodo_anterior,
    periodo_actual
):
    """
    Calcula métricas verificadas de dos
    meses completos para un mismo cliente.

    No consulta SQLite.
    No llama a OpenAI.
    """

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValueError("Cliente invalido.")

    if periodo_anterior >= periodo_actual:
        raise ValueError(
            "Los periodos estan desordenados."
        )

    anterior = resumir_mes(
        lecturas,
        periodo_anterior,
        cliente_id
    )

    actual = resumir_mes(
        lecturas,
        periodo_actual,
        cliente_id
    )

    return {
        "cliente_id": cliente_id,
        "anterior": anterior,
        "actual": actual,
        "variaciones": {
            "total_mensual_pct": variacion_porcentual(
                anterior["total_litros"],
                actual["total_litros"]
            ),
            "promedio_diario_pct": variacion_porcentual(
                anterior["promedio_diario_litros"],
                actual["promedio_diario_litros"]
            )
        }
    }


def formatear_litros(valor):
    """
    Oculta .0 en cantidades enteras,
    conservando hasta dos decimales.
    """

    if type(valor) not in (int, float):
        raise ValueError("Cantidad invalida.")

    return f"{valor:.2f}".rstrip("0").rstrip(".")


def presentar_consumo(datos, metrica="general"):
    """
    Presenta solo la métrica solicitada.

    Nunca interpreta números desde texto.
    """

    if metrica not in (
        "general",
        "promedio_diario",
        "total_mensual"
    ):
        raise ValueError("Metrica no permitida.")

    anterior = datos["anterior"]
    actual = datos["actual"]
    variaciones = datos["variaciones"]

    def porcentaje(valor):
        if valor is None:
            return (
                "No calculable porque "
                "el valor anterior fue cero."
            )

        return f"{valor:+.2f}%"

    mensaje_promedio = (
        "💧 **Promedio diario de consumo**\n\n"
        f"• {anterior['periodo']}: "
        f"**{anterior['promedio_diario_litros']:.2f} "
        "litros/día**\n"
        f"• {actual['periodo']}: "
        f"**{actual['promedio_diario_litros']:.2f} "
        "litros/día**\n\n"
        "Variación del promedio diario: "
        + porcentaje(
            variaciones["promedio_diario_pct"]
        )
    )
 
    mensaje_total = (
        "💧 **Consumo total mensual**\n\n"
        f"• {anterior['periodo']}: "
        f"**{formatear_litros(anterior['total_litros'])} litros**\n"
        f"• {actual['periodo']}: "
        f"**{formatear_litros(actual['total_litros'])} litros**\n\n"
        "Variación del total mensual: "
        + porcentaje(
            variaciones["total_mensual_pct"]
        )
    )

    if metrica == "promedio_diario":
        return mensaje_promedio

    if metrica == "total_mensual":
        return mensaje_total

    return (
        mensaje_total
        + "\n\n"
        + mensaje_promedio
    )
