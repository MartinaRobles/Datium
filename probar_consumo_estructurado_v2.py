
from modules.synthetic_consumption_v2 import (
    obtener_lecturas_sinteticas
)
from modules.structured_consumption_v2 import (
    calcular_comparacion_estructurada,
    presentar_consumo
)


cliente_id = 3

lecturas = obtener_lecturas_sinteticas(
    cliente_id
)

datos = calcular_comparacion_estructurada(
    lecturas=lecturas,
    cliente_id=cliente_id,
    periodo_anterior="2026-10",
    periodo_actual="2026-11"
)

print("\n=== COMPARACION GENERAL ===")
print(presentar_consumo(datos, "general"))

print("\n=== SOLO PROMEDIO DIARIO ===")
print(
    presentar_consumo(
        datos,
        "promedio_diario"
    )
)

print("\n=== SOLO TOTAL MENSUAL ===")
print(
    presentar_consumo(
        datos,
        "total_mensual"
    )
)
