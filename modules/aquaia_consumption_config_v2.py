
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

RUTA_DB_AQUAIA = (
    BASE_DIR / "database" / "aquaia.db"
)


ESQUEMA_AQUAIA = {
    "tabla_lecturas": "consumos",
    "columna_cuenta_lectura": "cuenta_id",
    "columna_fecha": "fecha_hora",
    "columna_litros": "litros",
    "tabla_cuentas": "cuentas",
    "columna_id_cuenta": "id",
    "columna_cliente_cuenta": "cliente_id"
}
