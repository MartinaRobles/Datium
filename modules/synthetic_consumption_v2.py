
from modules.structured_consumption_v2 import (
    fechas_del_mes
)


CONSUMOS_SINTETICOS = {
    3: {
        "2026-10": 100,
        "2026-11": 110
    },
    8: {
        "2026-10": 200,
        "2026-11": 150
    }
}


def obtener_lecturas_sinteticas(cliente_id):
    """
    Genera lecturas diarias ficticias.

    Cada cliente tiene valores diferentes.
    No accede a ninguna base de datos.
    """

    if (
        type(cliente_id) is not int
        or cliente_id not in CONSUMOS_SINTETICOS
    ):
        raise ValueError(
            "Cliente de prueba no autorizado."
        )

    lecturas = []

    for periodo, litros_por_dia in (
        CONSUMOS_SINTETICOS[cliente_id].items()
    ):
        for fecha in sorted(
            fechas_del_mes(periodo)
        ):
            lecturas.append({
                "cliente_id": cliente_id,
                "fecha": fecha,
                "litros": litros_por_dia
            })

    return lecturas
