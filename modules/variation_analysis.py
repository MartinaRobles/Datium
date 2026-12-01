
from database.connection import get_connection
from modules.historical_comparison import (
    obtener_periodos,
    formato_litros
)


def analizar_variacion(cliente_id, tipo="semana"):
    """
    Compara dos períodos completos y analiza
    en qué horarios cambió el consumo.

    Solo utiliza datos de SQLite.
    """

    if tipo not in ("semana", "mes"):
        raise ValueError("Período no válido.")

    periodos = obtener_periodos(cliente_id, tipo)

    if len(periodos) < 2:
        return {
            "disponible": False,
            "mensaje": (
                "Todavía no tengo dos períodos "
                "completos para analizar la variación."
            )
        }

    reciente, anterior = periodos

    conexion = get_connection()

    try:
        def obtener_perfil(periodo):

            filas = conexion.execute(
                """
                SELECT
                    CAST(SUBSTR(
                        co.fecha_hora, 12, 2
                    ) AS INTEGER) AS hora,
                    SUM(co.litros) AS litros
                FROM consumos AS co
                JOIN cuentas AS cu
                    ON co.cuenta_id = cu.id
                WHERE cu.cliente_id = ?
                  AND co.fecha_hora >= ?
                  AND co.fecha_hora < ?
                GROUP BY hora
                ORDER BY hora
                """,
                (
                    cliente_id,
                    periodo["inicio"].isoformat()
                    + " 00:00:00",
                    periodo["fin"].isoformat()
                    + " 00:00:00"
                )
            ).fetchall()

            return {
                fila["hora"]: float(fila["litros"])
                for fila in filas
            }

        perfil_actual = obtener_perfil(reciente)
        perfil_anterior = obtener_perfil(anterior)

    finally:
        conexion.close()

    # La validación de períodos completos
    # ya fue realizada en obtener_periodos().

    dias_actual = (
        reciente["fin"] - reciente["inicio"]
    ).days

    dias_anterior = (
        anterior["fin"] - anterior["inicio"]
    ).days

    # Normalizamos por día para comparar
    # meses con diferente duración.
    diferencias = {}

    for hora in range(24):
        promedio_actual = (
            perfil_actual.get(hora, 0)
            / dias_actual
        )

        promedio_anterior = (
            perfil_anterior.get(hora, 0)
            / dias_anterior
        )

        diferencias[hora] = (
            promedio_actual - promedio_anterior
        )

    hora_mayor_aumento = max(
        diferencias,
        key=diferencias.get
    )

    cambio_hora = diferencias[hora_mayor_aumento]

    # Horario nocturno experimental:
    # desde las 00:00 hasta las 05:59.
    horas_nocturnas = range(0, 6)

    nocturno_actual = sum(
        perfil_actual.get(h, 0)
        for h in horas_nocturnas
    ) / dias_actual

    nocturno_anterior = sum(
        perfil_anterior.get(h, 0)
        for h in horas_nocturnas
    ) / dias_anterior

    total_actual = reciente["litros"]
    total_anterior = anterior["litros"]

    promedio_diario_actual = (
        total_actual / dias_actual
    )

    promedio_diario_anterior = (
        total_anterior / dias_anterior
    )

    diferencia_diaria = (
        promedio_diario_actual
        - promedio_diario_anterior
    )

    porcentaje = None

    if promedio_diario_anterior > 0:
        porcentaje = (
            diferencia_diaria
            / promedio_diario_anterior
        ) * 100

    return {
        "disponible": True,
        "tipo": tipo,
        "actual": reciente,
        "anterior": anterior,
        "promedio_actual": promedio_diario_actual,
        "promedio_anterior": promedio_diario_anterior,
        "diferencia_diaria": diferencia_diaria,
        "porcentaje": porcentaje,
        "hora_mayor_aumento": hora_mayor_aumento,
        "cambio_hora": cambio_hora,
        "nocturno_actual": nocturno_actual,
        "nocturno_anterior": nocturno_anterior
    }


def responder_variacion(cliente_id, tipo="semana"):

    datos = analizar_variacion(cliente_id, tipo)

    if not datos["disponible"]:
        return datos["mensaje"]

    actual = datos["actual"]
    anterior = datos["anterior"]

    def rango(periodo):
        from datetime import timedelta

        ultimo = periodo["fin"] - timedelta(days=1)

        return (
            f"{periodo['inicio']:%d/%m/%Y} "
            f"al {ultimo:%d/%m/%Y}"
        )

    respuesta = (
        "¡Claro! 💧 Revisemos qué muestran "
        "tus mediciones.\n\n"
        f"**Período reciente:** {rango(actual)}\n"
        f"**Período de referencia:** "
        f"{rango(anterior)}\n\n"
        f"- Promedio diario reciente: "
        f"{formato_litros(datos['promedio_actual'])} L.\n"
        f"- Promedio diario anterior: "
        f"{formato_litros(datos['promedio_anterior'])} L.\n"
    )

    diferencia = datos["diferencia_diaria"]


    # Aclarar la diferencia entre las dos métricas.
    cambio_total = (
        actual["litros"] - anterior["litros"]
    )

    if cambio_total > 0:
        tendencia_total = "aumentó"
    elif cambio_total < 0:
        tendencia_total = "disminuyó"
    else:
        tendencia_total = "se mantuvo igual"

    respuesta += (
        "\n\n**Consumo total del período:** "
        f"{formato_litros(anterior['litros'])} L "
        "frente a "
        f"{formato_litros(actual['litros'])} L. "
        f"El total {tendencia_total}."
    )

    if (
        (cambio_total > 0 and diferencia < 0)
        or (cambio_total < 0 and diferencia > 0)
    ):
        respuesta += (
            "\n\n**Aclaración importante:** "
            "el consumo total y el promedio diario "
            "cambiaron en direcciones diferentes. "
            "Esto puede deberse a que los períodos "
            "tienen distinta duración. "
            "No significa que las mediciones "
            "se contradigan."
        )


    if diferencia > 0:
        respuesta += (
            "\nTu consumo promedio diario aumentó "
            f"{formato_litros(diferencia)} litros."
        )
    elif diferencia < 0:
        respuesta += (
            "\nTu consumo promedio diario disminuyó "
            f"{formato_litros(abs(diferencia))} litros."
        )
    else:
        respuesta += (
            "\nTu consumo promedio diario "
            "se mantuvo igual."
        )

    if datos["porcentaje"] is not None:
        respuesta += (
            f" La variación fue de "
            f"{datos['porcentaje']:+.1f}%."
        )

    
    # ----------------------------------------
    # EXPLICACIÓN SEGÚN LA TENDENCIA REAL
    # ----------------------------------------

    if diferencia > 0:

        respuesta += (
            "\n\n**¿Qué podría explicar el aumento?**\n\n"
            "Las mediciones muestran un mayor uso "
            "promedio de agua, pero no permiten "
            "determinar la causa exacta. "
            "Podría relacionarse con cambios "
            "en los hábitos de consumo."
        )

        if datos["cambio_hora"] > 0:
            hora = datos["hora_mayor_aumento"]

            respuesta += (
                "\n\nEl mayor aumento del promedio "
                "por franja horaria ocurrió entre "
                f"las {hora:02d}:00 y "
                f"las {(hora + 1) % 24:02d}:00."
            )

        if (
            datos["nocturno_actual"]
            > datos["nocturno_anterior"]
        ):
            respuesta += (
                "\n\nTambién se observa un aumento "
                "del consumo promedio nocturno. "
                "Podría ser útil revisar si existe "
                "algún uso continuo de agua durante "
                "la madrugada. Una posible fuga "
                "es una hipótesis que requeriría "
                "comprobación, no un diagnóstico."
            )

    elif diferencia < 0:

        respuesta += (
            "\n\n**¿Qué significa esta disminución?**\n\n"
            "Tus mediciones indican un menor "
            "consumo promedio diario en el "
            "período reciente.\n\n"
            "Esto podría relacionarse con "
            "cambios en los hábitos de uso "
            "o una menor utilización de agua. "
            "No puedo confirmar la causa exacta "
            "solamente con los registros.\n\n"
            "Si quieres, podemos comparar otros "
            "períodos para observar si esta "
            "disminución se mantiene."
        )

    else:

        respuesta += (
            "\n\n**Tu consumo promedio diario "
            "se mantuvo estable.**\n\n"
            "Los dos períodos tienen el mismo "
            "promedio diario registrado. "
            "Esto no significa necesariamente "
            "que hayas consumido lo mismo "
            "en cada hora."
        )

    # Advertencia sobre períodos separados.
    if anterior["fin"] != actual["inicio"]:

        respuesta += (
            "\n\n**Nota:** los períodos comparados "
            "no son consecutivos. Utilicé los "
            "últimos períodos completos disponibles."
        )

    return respuesta


if __name__ == "__main__":

    for cliente_id in [1, 3, 8]:

        print(f"\n--- CLIENTE {cliente_id} ---")

        print(responder_variacion(
            cliente_id,
            "semana"
        ))


def responder_comparacion_consistente(
    cliente_id,
    tipo="mes"
):
    """
    Utiliza un único análisis para informar
    consumo total y promedio diario.

    No confunde las tendencias de ambas métricas.
    """

    datos = analizar_variacion(cliente_id, tipo)

    if not datos["disponible"]:
        return datos["mensaje"]

    actual = datos["actual"]
    anterior = datos["anterior"]

    from datetime import timedelta

    fin_actual = actual["fin"] - timedelta(days=1)
    fin_anterior = anterior["fin"] - timedelta(days=1)

    total_actual = actual["litros"]
    total_anterior = anterior["litros"]

    promedio_actual = datos["promedio_actual"]
    promedio_anterior = datos["promedio_anterior"]

    def tendencia(nuevo, antiguo):
        if nuevo > antiguo:
            return "aumentó"
        if nuevo < antiguo:
            return "disminuyó"
        return "se mantuvo igual"

    tendencia_total = tendencia(
        total_actual, total_anterior
    )

    tendencia_promedio = tendencia(
        promedio_actual, promedio_anterior
    )

    respuesta = (
        "¡Claro! 💧 Revisé tus últimos "
        "dos períodos completos.\n\n"
        f"**Período anterior:** "
        f"{anterior['inicio']} al "
        f"{fin_anterior}\n\n"
        f"**Período reciente:** "
        f"{actual['inicio']} al "
        f"{fin_actual}\n\n"
        "**Consumo total:**\n"
        f"- Anterior: {formato_litros(total_anterior)} L\n"
        f"- Reciente: {formato_litros(total_actual)} L\n"
        f"- El total {tendencia_total}.\n\n"
        "**Consumo promedio diario:**\n"
        f"- Anterior: {formato_litros(promedio_anterior)} L/día\n"
        f"- Reciente: {formato_litros(promedio_actual)} L/día\n"
        f"- El promedio {tendencia_promedio}."
    )

    if tendencia_total != tendencia_promedio:
        respuesta += (
            "\n\n**Un detalle importante:** "
            "el total y el promedio diario muestran "
            "tendencias diferentes. Esto puede suceder "
            "cuando los períodos tienen distinta "
            "cantidad de días."
        )

    if anterior["fin"] != actual["inicio"]:
        respuesta += (
            "\n\nLos períodos no son consecutivos: "
            "son los últimos completos disponibles."
        )

    respuesta += (
        "\n\nLas mediciones muestran cómo cambió "
        "tu consumo, pero no confirman la causa "
        "de la variación."
    )

    return respuesta

