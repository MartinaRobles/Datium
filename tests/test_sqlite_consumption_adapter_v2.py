
import sqlite3
import tempfile
import unittest
from pathlib import Path

from modules.structured_consumption_v2 import (
    fechas_del_mes
)
from modules.sqlite_consumption_adapter_v2 import (
    cargar_consumo_horario,
    ErrorAdaptadorConsumo
)


ESQUEMA_PRUEBA = {
    "tabla_lecturas": "horas_demo",
    "columna_cuenta_lectura": "cuenta_ref",
    "columna_fecha": "momento",
    "columna_litros": "volumen",
    "tabla_cuentas": "cuentas_demo",
    "columna_id_cuenta": "cuenta_ref",
    "columna_cliente_cuenta": "propietario_ref"
}


class PruebasAdaptadorSQLite(unittest.TestCase):

    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()

        self.ruta = (
            Path(self.temporal.name)
            / "prueba_aquaia.db"
        )

        conexion = sqlite3.connect(self.ruta)

        conexion.executescript("""
            CREATE TABLE cuentas_demo (
                cuenta_ref INTEGER PRIMARY KEY,
                propietario_ref INTEGER NOT NULL
            );

            CREATE TABLE horas_demo (
                cuenta_ref INTEGER NOT NULL,
                momento TEXT NOT NULL,
                volumen INTEGER NOT NULL
            );
        """)

        conexion.executemany(
            """
            INSERT INTO cuentas_demo
            VALUES (?, ?)
            """,
            [
                (101, 3),
                (808, 8)
            ]
        )

        for cuenta_id, base in (
            (101, 5),
            (808, 20)
        ):
            for periodo, litros_hora in (
                ("2026-10", base),
                ("2026-11", base + 1)
            ):
                for fecha in fechas_del_mes(periodo):
                    for hora in range(24):
                        conexion.execute(
                            """
                            INSERT INTO horas_demo
                            VALUES (?, ?, ?)
                            """,
                            (
                                cuenta_id,
                                f"{fecha} {hora:02d}:00:00",
                                litros_hora
                            )
                        )

        conexion.commit()
        conexion.close()

    
    def test_admite_litros_decimales(self):

        conexion = sqlite3.connect(self.ruta)

        conexion.execute(
            """
            UPDATE horas_demo
            SET volumen = 5.5
            WHERE cuenta_ref = 101
              AND momento = '2026-10-01 00:00:00'
            """
        )

        conexion.commit()
        conexion.close()

        datos = self.calcular()

        self.assertEqual(
            datos["anterior"]["total_litros"],
            3720.5
        )

        self.assertEqual(
            datos["actual"]["total_litros"],
            4320
        )


    def tearDown(self):
        self.temporal.cleanup()

    def calcular(self, cliente=3, cuenta=101):
        return cargar_consumo_horario(
            ruta_db=self.ruta,
            esquema=ESQUEMA_PRUEBA,
            cliente_id=cliente,
            cuenta_id=cuenta,
            periodo_anterior="2026-10",
            periodo_actual="2026-11"
        )

    def test_calcula_totales_y_promedios(self):
        datos = self.calcular()

        self.assertEqual(
            datos["anterior"]["total_litros"],
            3720
        )
        self.assertEqual(
            datos["actual"]["total_litros"],
            4320
        )
        self.assertEqual(
            datos["anterior"]["promedio_diario_litros"],
            120
        )
        self.assertEqual(
            datos["actual"]["promedio_diario_litros"],
            144
        )

    def test_aisla_clientes(self):
        datos = self.calcular(
            cliente=8,
            cuenta=808
        )

        self.assertEqual(
            datos["anterior"]["promedio_diario_litros"],
            480
        )

    def test_rechaza_cuenta_ajena(self):
        with self.assertRaises(
            ErrorAdaptadorConsumo
        ):
            self.calcular(
                cliente=3,
                cuenta=808
            )

    def test_rechaza_cuenta_inexistente(self):
        with self.assertRaises(
            ErrorAdaptadorConsumo
        ):
            self.calcular(
                cliente=3,
                cuenta=999
            )

    def test_rechaza_esquema_incorrecto(self):
        esquema = dict(ESQUEMA_PRUEBA)
        esquema["tabla_lecturas"] = (
            "tabla_inexistente"
        )

        with self.assertRaises(
            ErrorAdaptadorConsumo
        ):
            cargar_consumo_horario(
                self.ruta,
                esquema,
                3,
                101,
                "2026-10",
                "2026-11"
            )

    def test_rechaza_hora_duplicada(self):
        conexion = sqlite3.connect(self.ruta)

        conexion.execute(
            """
            INSERT INTO horas_demo
            VALUES (?, ?, ?)
            """,
            (
                101,
                "2026-11-01 00:00:00",
                6
            )
        )

        conexion.commit()
        conexion.close()

        with self.assertRaises(
            ErrorAdaptadorConsumo
        ):
            self.calcular()

    def test_rechaza_hora_faltante(self):
        conexion = sqlite3.connect(self.ruta)

        conexion.execute(
            """
            DELETE FROM horas_demo
            WHERE cuenta_ref = ?
              AND momento = ?
            """,
            (
                101,
                "2026-11-01 00:00:00"
            )
        )

        conexion.commit()
        conexion.close()

        with self.assertRaises(
            ErrorAdaptadorConsumo
        ):
            self.calcular()

    def test_rechaza_volumen_negativo(self):
        conexion = sqlite3.connect(self.ruta)

        conexion.execute(
            """
            UPDATE horas_demo
            SET volumen = -10
            WHERE cuenta_ref = 101
              AND momento = '2026-11-01 00:00:00'
            """
        )

        conexion.commit()
        conexion.close()

        with self.assertRaises(
            ErrorAdaptadorConsumo
        ):
            self.calcular()


if __name__ == "__main__":
    unittest.main()
