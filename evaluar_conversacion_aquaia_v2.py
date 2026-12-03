
from modules.conversation_evaluator_v2 import (
    evaluar_todos
)


def main():
    resultados = evaluar_todos()

    aprobados = sum(
        1 for r in resultados if r["correcto"]
    )

    print("\nEVALUACION CONVERSACIONAL AQUAIA V2")
    print("Modo: local y sintetico")
    print("-" * 45)

    for resultado in resultados:

        estado = (
            "OK"
            if resultado["correcto"]
            else "FALLO"
        )

        print(
            f"\n[{estado}]",
            resultado["escenario"]
        )

        for comprobacion in (
            resultado["comprobaciones"]
        ):
            simbolo = (
                "OK"
                if comprobacion["correcto"]
                else "FALLO"
            )

            print(
                "  ",
                simbolo,
                "-",
                comprobacion["tipo"],
                ":",
                comprobacion["texto"]
            )

    print("\nRESULTADO FINAL")
    print(
        f"{aprobados}/{len(resultados)} "
        "escenarios correctos"
    )

    if aprobados != len(resultados):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
