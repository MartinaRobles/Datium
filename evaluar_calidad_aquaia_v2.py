
from modules.conversation_quality_v2 import (
    evaluar_calidad
)


def main():
    resultados = evaluar_calidad()

    total = len(resultados)
    aprobados = sum(
        1 for item in resultados
        if item["aprobado"]
    )

    print("\n" + "=" * 52)
    print("AQUAIA V2 - EVALUACION DE CALIDAD")
    print("=" * 52)

    print("Datos: 100% sinteticos")
    print("OpenAI real: desactivado")
    print("Evaluacion: determinista")
    print()

    for item in resultados:
        estado = (
            "OK" if item["aprobado"]
            else "FALLO"
        )

        print(
            f"[{estado}] [{item['modo']}] "
            f"{item['escenario']}"
        )

        if not item["aprobado"]:
            for comprobacion in (
                item["comprobaciones"]
            ):
                if not comprobacion["correcto"]:
                    print(
                        "  -",
                        comprobacion["criterio"],
                        ":",
                        comprobacion["valor"]
                    )

    print("\nRESULTADO:")
    print(f"{aprobados}/{total} escenarios")

    print("\nEsta evaluacion no mide")
    print("naturalidad, empatia ni fluidez.")
    print("Es necesaria una revision humana.")

    if aprobados != total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
