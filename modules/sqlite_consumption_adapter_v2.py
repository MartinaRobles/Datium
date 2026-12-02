
import math
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from modules.structured_consumption_v2 import (
    fechas_del_mes,
    calcular_comparacion_estructurada
)


class ErrorAdaptadorConsumo(ValueError):
    pass


def identificador(nombre):
    """
    Solo permite identificadores SQL simples.
    Los valores de cliente y cuenta siempre
    se envían mediante parámetros.
    """
    if (
        not isinstance(nombre, str)
        or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*",
            nombre
        )
    ):
        raise ErrorAdaptadorConsumo(
            "Identificador SQL inválido."
        )

    return '"' + nombre + '"'


def verificar_columnas(conexion, tabla, columnas):
    tabla_sql = identificador(tabla)

    existentes = {
        fila["name"]
        for fila in conexion.execute(
            f"PRAGMA table_info({tabla_sql})"
        )
    }

    if not existentes or not set(columnas).issubset(
        existentes
    ):
        raise ErrorAdaptadorConsumo(
            "El esquema configurado no coincide "
            "con la base de datos."
        )


def cargar_consumo_horario(
    ruta_db,
    esquema,
    cliente_id,
    cuenta_id,
    periodo_anterior,
    periodo_actual
):
    """
    Lee horas completas de dos meses.

    Solo admite valores enteros de litros
    consumidos por hora.

    NO admite lecturas acumuladas.
    NO escribe en SQLite.
    """

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ErrorAdaptadorConsumo(
            "Cliente inválido."
        )

    if type(cuenta_id) is not int or cuenta_id <= 0:
        raise ErrorAdaptadorConsumo(
            "Cuenta inválida."
        )

    claves = {
        "tabla_lecturas",
        "columna_cuenta_lectura",
        "columna_fecha",
        "columna_litros",
        "tabla_cuentas",
        "columna_id_cuenta",
        "columna_cliente_cuenta"
    }

    if not isinstance(esquema, dict) or set(esquema) != claves:
        raise ErrorAdaptadorConsumo(
            "Configuración de esquema incompleta."
        )

    q = {
        clave: identificador(valor)
        for clave, valor in esquema.items()
    }

    meses = (
        periodo_anterior,
        periodo_actual
    )

    fechas_esperadas = set()

    for mes in meses:
        fechas_esperadas.update(
            fechas_del_mes(mes)
        )

    ruta = Path(ruta_db).resolve()

    if not ruta.is_file():
        raise ErrorAdaptadorConsumo(
            "La base de datos no existe."
        )

    conexion = sqlite3.connect(
        ruta.as_uri() + "?mode=ro",
        uri=True
    )

    conexion.row_factory = sqlite3.Row

    try:
        conexion.execute("PRAGMA query_only = ON")

        verificar_columnas(
            conexion,
            esquema["tabla_lecturas"],
            [
                esquema["columna_cuenta_lectura"],
                esquema["columna_fecha"],
                esquema["columna_litros"]
            ]
        )

        verificar_columnas(
            conexion,
            esquema["tabla_cuentas"],
            [
                esquema["columna_id_cuenta"],
                esquema["columna_cliente_cuenta"]
            ]
        )

        # Evita que una relación duplicada entre
        # cuenta y cliente multiplique las lecturas.
        consulta_cuentas = f"""
            SELECT COUNT(*) AS total
            FROM {q["tabla_cuentas"]}
            WHERE {q["columna_id_cuenta"]} = ?
              AND {q["columna_cliente_cuenta"]} = ?
        """

        cantidad = conexion.execute(
            consulta_cuentas,
            (cuenta_id, cliente_id)
        ).fetchone()["total"]

        if cantidad != 1:
            raise ErrorAdaptadorConsumo(
                "La cuenta no está autorizada "
                "o su relación es ambigua."
            )

        consulta = f"""
            SELECT
                {q["columna_fecha"]} AS fecha_hora,
                {q["columna_litros"]} AS litros
            FROM {q["tabla_lecturas"]}
            WHERE {q["columna_cuenta_lectura"]} = ?
              AND (
                substr({q["columna_fecha"]}, 1, 7) = ?
                OR substr({q["columna_fecha"]}, 1, 7) = ?
              )
        """

        registros = conexion.execute(
            consulta,
            (
                cuenta_id,
                periodo_anterior,
                periodo_actual
            )
        ).fetchall()

    finally:
        conexion.close()

    horas = {}
    totales_diarios = {
        fecha: 0
        for fecha in fechas_esperadas
    }

    for fila in registros:

        fecha_hora = fila["fecha_hora"]
        litros = fila["litros"]

        if not isinstance(fecha_hora, str):
            raise ErrorAdaptadorConsumo(
                "Fecha horaria inválida."
            )

        # Formato temporal esperado:
        # AAAA-MM-DD HH:MM:SS
        try:
            momento = datetime.strptime(
                fecha_hora,
                "%Y-%m-%d %H:%M:%S"
            )
        except ValueError:
            raise ErrorAdaptadorConsumo(
                "Formato horario no compatible."
            )

        # Exigimos registro al inicio de la hora.
        if momento.minute != 0 or momento.second != 0:
            raise ErrorAdaptadorConsumo(
                "Lectura fuera del inicio de hora."
            )

        fecha = momento.date().isoformat()

        if fecha not in fechas_esperadas:
            raise ErrorAdaptadorConsumo(
                "Lectura fuera del periodo."
            )

        if (
            type(litros) not in (int, float)
            or not math.isfinite(litros)
            or litros < 0
        ):
            raise ErrorAdaptadorConsumo(
                "Litros horarios inválidos."
            )

        clave = (
            fecha,
            momento.hour
        )

        if clave in horas:
            raise ErrorAdaptadorConsumo(
                "Hora duplicada."
            )

        horas[clave] = litros
        totales_diarios[fecha] += litros

    # Para esta versión de pruebas usamos días
    # de exactamente 24 registros horarios.
    # Las zonas con cambios de horario se
    # tratarán explícitamente más adelante.
    for fecha in fechas_esperadas:

        horas_del_dia = {
            hora
            for dia, hora in horas
            if dia == fecha
        }

        if horas_del_dia != set(range(24)):
            raise ErrorAdaptadorConsumo(
                "Cobertura horaria incompleta."
            )

    lecturas_diarias = [
        {
            "cliente_id": cliente_id,
            "fecha": fecha,
            "litros": totales_diarios[fecha]
        }
        for fecha in sorted(fechas_esperadas)
    ]

    return calcular_comparacion_estructurada(
        lecturas=lecturas_diarias,
        cliente_id=cliente_id,
        periodo_anterior=periodo_anterior,
        periodo_actual=periodo_actual
    )
