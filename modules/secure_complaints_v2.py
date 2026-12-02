
import hashlib
import json
import sqlite3
from datetime import datetime, timezone

from database.connection import get_connection
from modules.complaint_draft_v2 import crear_borrador


def preparar_tabla_idempotencia(conexion):
    """
    Crea una tabla auxiliar sin modificar
    las solicitudes existentes.
    """

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS solicitudes_operaciones_v2 (
            token TEXT PRIMARY KEY,
            cliente_id INTEGER NOT NULL,
            datos_hash TEXT NOT NULL,
            solicitud_id INTEGER NOT NULL,
            fecha_registro TEXT NOT NULL
        )
    """)


def calcular_hash(borrador, cliente_id):
    datos = {
        "cliente_id": cliente_id,
        "tipo": borrador["tipo"],
        "descripcion": borrador["descripcion"],
        "ubicacion": borrador["ubicacion"]
    }

    contenido = json.dumps(
        datos,
        ensure_ascii=False,
        sort_keys=True
    )

    return hashlib.sha256(
        contenido.encode("utf-8")
    ).hexdigest()


def guardar_solicitud_segura(cliente_id, borrador):
    """
    Registra una solicitud confirmada.

    El token identifica la operación y
    evita duplicados incluso si se reintenta.

    Solo para el entorno de datos ficticios.
    """

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValueError("Cliente de prueba inválido.")

    if not isinstance(borrador, dict):
        raise ValueError("Borrador inválido.")

    if borrador.get("estado") not in (
        "confirmado_sin_guardar",
        "registrado"
    ):
        raise ValueError(
            "Debes confirmar la solicitud antes de guardarla."
        )

    token = borrador.get("token")

    if not isinstance(token, str) or not token:
        raise ValueError("Falta el token de operación.")

    # Validar nuevamente los campos, incluso
    # cuando provengan de una interfaz.
    validado = crear_borrador(
        borrador.get("tipo"),
        borrador.get("descripcion"),
        borrador.get("ubicacion")
    )

    datos_hash = calcular_hash(validado, cliente_id)

    conexion = get_connection()

    try:
        # Bloquea otras escrituras hasta terminar
        # la operación o revertirla.
        conexion.execute("BEGIN IMMEDIATE")

        preparar_tabla_idempotencia(conexion)

        operacion = conexion.execute(
            """
            SELECT cliente_id, datos_hash, solicitud_id
            FROM solicitudes_operaciones_v2
            WHERE token = ?
            """,
            (token,)
        ).fetchone()

        if operacion is not None:
            if (
                operacion["cliente_id"] != cliente_id
                or operacion["datos_hash"] != datos_hash
            ):
                raise ValueError(
                    "El token ya corresponde a otra operación."
                )

            solicitud_id = operacion["solicitud_id"]

            conexion.commit()

            borrador["estado"] = "registrado"
            borrador["solicitud_id"] = solicitud_id

            return {
                "solicitud_id": solicitud_id,
                "nuevo_registro": False
            }

        # Identificamos las columnas reales.
        columnas = {
            fila["name"]: fila
            for fila in conexion.execute(
                "PRAGMA table_info(solicitudes)"
            ).fetchall()
        }

        campos = {
            "cliente_id": cliente_id,
            "tipo": validado["tipo"],
            "descripcion": validado["descripcion"],
            "ubicacion": validado["ubicacion"],
            "estado": "recibida",
            "prioridad": "normal",
            "fecha_creacion": datetime.now(
                timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S")
        }

        obligatorios = {
            "cliente_id",
            "tipo",
            "descripcion",
            "ubicacion"
        }

        if not obligatorios.issubset(columnas):
            raise RuntimeError(
                "La tabla solicitudes no tiene "
                "las columnas esperadas. "
                "No se ha guardado la solicitud."
            )

        # Insertamos solo columnas conocidas
        # que realmente existen en SQLite.
        campos = {
            nombre: valor
            for nombre, valor in campos.items()
            if nombre in columnas
        }

        # No omitimos columnas adicionales que
        # SQLite marque como obligatorias.
        for nombre, info in columnas.items():
            if nombre in campos:
                continue

            if info["pk"]:
                continue

            if info["notnull"] and info["dflt_value"] is None:
                raise RuntimeError(
                    "Existe una columna obligatoria "
                    "sin configuración de guardado: "
                    + nombre
                )

        nombres = list(campos)
        marcadores = ", ".join("?" for _ in nombres)

        sql = (
            "INSERT INTO solicitudes ("
            + ", ".join(nombres)
            + ") VALUES ("
            + marcadores
            + ")"
        )

        cursor = conexion.execute(
            sql,
            tuple(campos.values())
        )

        solicitud_id = cursor.lastrowid

        conexion.execute(
            """
            INSERT INTO solicitudes_operaciones_v2 (
                token,
                cliente_id,
                datos_hash,
                solicitud_id,
                fecha_registro
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                token,
                cliente_id,
                datos_hash,
                solicitud_id,
                datetime.now(timezone.utc).isoformat()
            )
        )

        # Ambas escrituras se confirman juntas.
        conexion.commit()

        borrador["estado"] = "registrado"
        borrador["solicitud_id"] = solicitud_id

        return {
            "solicitud_id": solicitud_id,
            "nuevo_registro": True
        }

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


def consultar_operacion(cliente_id, token):
    """
    Comprueba si una operación de registro
    ya fue confirmada en SQLite.

    Devuelve:
    - dict con solicitud_id si existe.
    - None si no aparece.
    - Lanza excepción si SQLite no responde.

    No modifica datos.
    """

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValueError("Cliente de prueba inválido.")

    if not isinstance(token, str) or not token:
        raise ValueError("Token inválido.")

    conexion = get_connection()

    try:
        # Solo consultamos. No creamos tablas.
        operacion = conexion.execute(
            """
            SELECT cliente_id, solicitud_id
            FROM solicitudes_operaciones_v2
            WHERE token = ?
            """,
            (token,)
        ).fetchone()

        if operacion is None:
            return None

        if operacion["cliente_id"] != cliente_id:
            raise PermissionError(
                "Operación no autorizada."
            )

        return {
            "solicitud_id": operacion["solicitud_id"],
            "registrada": True
        }

    finally:
        conexion.close()
