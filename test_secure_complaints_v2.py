
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from modules.complaint_draft_v2 import (
    crear_borrador,
    confirmar_borrador
)

from modules.secure_complaints_v2 import (
    guardar_solicitud_segura
)


class PruebasRegistroSeguro(unittest.TestCase):

    def setUp(self):

        archivo = tempfile.NamedTemporaryFile(
            suffix=".db",
            delete=False
        )

        self.ruta = archivo.name
        archivo.close()

        conexion = sqlite3.connect(self.ruta)

        conexion.execute("""
            CREATE TABLE solicitudes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER NOT NULL,
                tipo TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                ubicacion TEXT NOT NULL,
                fecha_creacion TEXT,
                estado TEXT,
                prioridad TEXT
            )
        """)

        conexion.commit()
        conexion.close()

        def conexion_prueba():
            con = sqlite3.connect(self.ruta)
            con.row_factory = sqlite3.Row
            return con

        self.parche = patch(
            "modules.secure_complaints_v2.get_connection",
            side_effect=conexion_prueba
        )

        self.parche.start()

    def tearDown(self):
        self.parche.stop()
        os.remove(self.ruta)

    def crear_confirmado(self):

        borrador = crear_borrador(
            "Baja presión",
            "Problema ficticio de baja presión",
            "Sector de prueba"
        )

        confirmar_borrador(borrador)

        return borrador

    def contar_solicitudes(self):

        conexion = sqlite3.connect(self.ruta)

        try:
            return conexion.execute(
                "SELECT COUNT(*) FROM solicitudes"
            ).fetchone()[0]

        finally:
            conexion.close()

    def test_guarda_una_solicitud(self):

        borrador = self.crear_confirmado()

        resultado = guardar_solicitud_segura(
            3, borrador
        )

        self.assertTrue(resultado["nuevo_registro"])
        self.assertEqual(self.contar_solicitudes(), 1)

    def test_reintento_no_duplica(self):

        borrador = self.crear_confirmado()

        primero = guardar_solicitud_segura(
            3, borrador
        )

        segundo = guardar_solicitud_segura(
            3, borrador
        )

        self.assertEqual(
            primero["solicitud_id"],
            segundo["solicitud_id"]
        )

        self.assertFalse(segundo["nuevo_registro"])
        self.assertEqual(self.contar_solicitudes(), 1)

    def test_no_guarda_sin_confirmacion(self):

        borrador = crear_borrador(
            "Baja presión",
            "Problema ficticio de baja presión",
            "Sector de prueba"
        )

        with self.assertRaises(ValueError):
            guardar_solicitud_segura(3, borrador)

        self.assertEqual(self.contar_solicitudes(), 0)

    def test_token_no_se_reutiliza_para_otro_cliente(self):

        borrador = self.crear_confirmado()

        guardar_solicitud_segura(3, borrador)

        with self.assertRaises(ValueError):
            guardar_solicitud_segura(8, borrador)

        self.assertEqual(self.contar_solicitudes(), 1)

    def test_mismo_token_con_datos_distintos(self):

        borrador = self.crear_confirmado()
        guardar_solicitud_segura(3, borrador)

        borrador["descripcion"] = (
            "Otra descripción ficticia diferente"
        )

        with self.assertRaises(ValueError):
            guardar_solicitud_segura(3, borrador)

        self.assertEqual(self.contar_solicitudes(), 1)


if __name__ == "__main__":
    unittest.main()
