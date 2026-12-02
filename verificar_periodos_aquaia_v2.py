
import sqlite3

from modules.aquaia_consumption_config_v2 import (
    RUTA_DB_AQUAIA
)


def main():

    if not RUTA_DB_AQUAIA.is_file():
        print("No se encontro la base de datos.")
        return

    conexion = sqlite3.connect(
        RUTA_DB_AQUAIA.resolve().as_uri()
        + "?mode=ro",
        uri=True
    )

    try:
        conexion.execute("PRAGMA query_only = ON")

        print("\nCUENTAS DEL CLIENTE DEMO 03")

        cuentas = conexion.execute(
            """
            SELECT id, numero_cuenta
            FROM cuentas
            WHERE cliente_id = ?
            ORDER BY id
            """,
            (3,)
        ).fetchall()

        for cuenta in cuentas:
            print(
                "ID de cuenta:",
                cuenta[0]
            )

        print("\nPERIODOS CON LECTURAS")

        for cuenta in cuentas:

            periodos = conexion.execute(
                """
                SELECT
                    substr(fecha_hora, 1, 7) AS periodo,
                    COUNT(*) AS registros
                FROM consumos
                WHERE cuenta_id = ?
                GROUP BY substr(fecha_hora, 1, 7)
                ORDER BY periodo DESC
                """,
                (cuenta[0],)
            ).fetchall()

            print("\nCuenta:", cuenta[0])

            for periodo, registros in periodos:
                print(
                    periodo,
                    "-",
                    registros,
                    "lecturas horarias"
                )

        print("\nConsulta de solo lectura finalizada.")

    finally:
        conexion.close()


if __name__ == "__main__":
    main()
