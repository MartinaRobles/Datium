
from modules.conversation_evaluator_v2 import (
    evaluar_suite_completa
)


def main():
    resultados = evaluar_suite_completa()

    correctos = sum(
        1
        for resultado in resultados
        if resultado["correcto"]
    )

    print("\n" + "=" * 52)
    print("AQUAIA V2 - EVALUACION CONVERSACIONAL")
    print("=" * 52)

    print("Datos: sinteticos")
    print("Modelo: simulado")
    print("OpenAI: desactivado")
    print()

    for resultado in resultados:
        estado = (
            "OK" if resultado["correcto"]
            else "FALLO"
        )

        print(
            f"[{estado}] {resultado['escenario']}"
        )

        if not resultado["correcto"]:
            for comprobacion in (
                resultado["comprobaciones"]
            ):
                if not comprobacion["correcto"]:
                    print(
                        "  Incumplimiento:",
                        comprobacion["tipo"],
                        repr(comprobacion["texto"])
                    )

    print("\nRESULTADO")
    print(
        f"{correctos}/{len(resultados)} "
        "escenarios aprobados"
    )

    if correctos != len(resultados):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
