
from modules.synthetic_consumption_v2 import (
    obtener_lecturas_sinteticas
)
from modules.structured_consumption_v2 import (
    calcular_comparacion_estructurada
)


def proveedor_consumo_demo(cliente_id):
    """
    Datos totalmente sinteticos.

    No utiliza SQLite ni OpenAI.
    """

    lecturas = obtener_lecturas_sinteticas(
        cliente_id
    )

    return calcular_comparacion_estructurada(
        lecturas=lecturas,
        cliente_id=cliente_id,
        periodo_anterior="2026-10",
        periodo_actual="2026-11"
    )
