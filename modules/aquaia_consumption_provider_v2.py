
from modules.sqlite_consumption_adapter_v2 import (
    cargar_consumo_horario
)
from modules.aquaia_consumption_config_v2 import (
    RUTA_DB_AQUAIA,
    ESQUEMA_AQUAIA
)


def crear_proveedor_consumo_aquaia(
    cuenta_id,
    periodo_anterior,
    periodo_actual
):
    """
    Devuelve un proveedor de consumo
    vinculado a una cuenta y dos meses.

    El cliente se recibe del backend
    durante la llamada y se comprueba
    contra la relación cuentas.cliente_id.

    No registra solicitudes.
    """

    if type(cuenta_id) is not int or cuenta_id <= 0:
        raise ValueError("Cuenta inválida.")

    def proveedor(cliente_id):

        return cargar_consumo_horario(
            ruta_db=RUTA_DB_AQUAIA,
            esquema=ESQUEMA_AQUAIA,
            cliente_id=cliente_id,
            cuenta_id=cuenta_id,
            periodo_anterior=periodo_anterior,
            periodo_actual=periodo_actual
        )

    return proveedor
