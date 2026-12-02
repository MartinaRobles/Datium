
import sqlite3
from pathlib import Path


# Base de datos ficticia de AquaIA.
RUTA_DB = (
    Path(__file__).resolve().parent
    / "database"
    / "aquaia.db"
)

PALABRAS_TABLAS = (
    "consumo",
    "consum",
    "lectura",
    "reading",
    "medicion",
    "medidor"
)

PALABRAS_COLUMNAS = (
    "fecha",
    "date",
    "hora",
    "time",
    "timestamp",
    "consumo",
    "litro",
    "volume",
    "lectura",
    "reading",
    "cliente_id",
    "cuenta_id",
    "medidor_id"
)


def nombre_sql(nombre):
    """
    Escapa identificadores SQLite.
    """
    return '"' + nombre.replace('"', '""') + '"'


def inspeccionar():
    print("=" * 55)
    print("AQUAIA V2 - DIAGNOSTICO DE CONSUMO")
    print("=" * 55)

    if not RUTA_DB.is_file():
        print(
            "ERROR: No se encontro la base "
            "database/aquaia.db"
        )
        return

    # Abrimos SQLite en modo de solo lectura.
    # No se crea ni modifica ninguna tabla.
    uri = RUTA_DB.as_uri() + "?mode=ro"

    conexion = sqlite3.connect(
        uri,
        uri=True
    )

    conexion.row_factory = sqlite3.Row

    try:
        conexion.execute("PRAGMA query_only = ON")

        tablas = conexion.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

        print("\n1. TABLAS DISPONIBLES")

        for fila in tablas:
            print(" -", fila["name"])

        print("\n2. TABLAS CANDIDATAS DE CONSUMO")

        candidatas = []

        for fila in tablas:
            tabla = fila["name"]

            columnas = conexion.execute(
                "PRAGMA table_info("
                + nombre_sql(tabla)
                + ")"
            ).fetchall()

            nombres_columnas = [
                columna["name"]
                for columna in columnas
            ]

            texto_tabla = tabla.lower()

            es_candidata = any(
                palabra in texto_tabla
                for palabra in PALABRAS_TABLAS
            )

            if not es_candidata:
                es_candidata = any(
                    any(
                        palabra in nombre.lower()
                        for palabra in (
                            "consumo",
                            "litro",
                            "lectura",
                            "reading"
                        )
                    )
                    for nombre in nombres_columnas
                )

            if not es_candidata:
                continue

            candidatas.append(tabla)

            print("\nTABLA:", tabla)

            print("Columnas:")

            for columna in columnas:
                print(
                    " -",
                    columna["name"],
                    "| Tipo:",
                    columna["type"],
                    "| PK:",
                    columna["pk"]
                )

            relaciones = conexion.execute(
                "PRAGMA foreign_key_list("
                + nombre_sql(tabla)
                + ")"
            ).fetchall()

            if relaciones:
                print("Relaciones:")

                for relacion in relaciones:
                    print(
                        " -",
                        relacion["from"],
                        "->",
                        relacion["table"],
                        ".",
                        relacion["to"]
                    )

            total = conexion.execute(
                "SELECT COUNT(*) AS total FROM "
                + nombre_sql(tabla)
            ).fetchone()["total"]

            print("Cantidad de filas:", total)

            # Solo columnas relacionadas con
            # consumo, fechas o claves técnicas.
            # No mostramos nombres, direcciones,
            # correos, contraseñas ni tokens.
            permitidas = [
                nombre
                for nombre in nombres_columnas
                if any(
                    palabra in nombre.lower()
                    for palabra in PALABRAS_COLUMNAS
                )
            ]

            if permitidas:
                consulta = (
                    "SELECT "
                    + ", ".join(
                        nombre_sql(nombre)
                        for nombre in permitidas
                    )
                    + " FROM "
                    + nombre_sql(tabla)
                    + " LIMIT 3"
                )

                filas_ejemplo = conexion.execute(
                    consulta
                ).fetchall()

                print(
                    "Muestras tecnicas "
                    "(base ficticia):"
                )

                for muestra in filas_ejemplo:
                    print(dict(muestra))

        print("\n3. RESUMEN")

        if candidatas:
            print(
                "Tablas candidatas:",
                ", ".join(candidatas)
            )
        else:
            print(
                "No se identificaron tablas "
                "de consumo automaticamente."
            )

        print("\nDiagnostico finalizado.")
        print("No se realizaron escrituras.")

    finally:
        conexion.close()


if __name__ == "__main__":
    inspeccionar()
