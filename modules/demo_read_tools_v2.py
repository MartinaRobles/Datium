
import json


DEUDAS_FICTICIAS = {
    3: 15000,
    8: 28000
}

SOLICITUDES_FICTICIAS = {
    3: {
        "encontrada": True,
        "numero": 1003,
        "tipo": "Baja presión",
        "estado": "recibida",
        "explicacion_estado": (
            "Solicitud ficticia recibida."
        )
    },
    8: {
        "encontrada": True,
        "numero": 1008,
        "tipo": "Corte de suministro",
        "estado": "en revisión",
        "explicacion_estado": (
            "Solicitud ficticia en revisión."
        )
    }
}


def ejecutar_lectura_demo(
    nombre,
    argumentos,
    cliente_id
):
    """
    Reemplaza solamente las lecturas
    durante la demostración.

    No accede a SQLite.
    """

    if (
        type(cliente_id) is not int
        or cliente_id not in DEUDAS_FICTICIAS
    ):
        return json.dumps({
            "error": "cliente_no_autorizado"
        })

    try:
        datos = json.loads(argumentos)
    except (ValueError, TypeError):
        return json.dumps({
            "error": "argumentos_invalidos"
        })

    if datos != {}:
        return json.dumps({
            "error": "argumentos_no_permitidos"
        })

    if nombre == "consultar_deuda":
        return json.dumps({
            "monto_pendiente_clp": (
                DEUDAS_FICTICIAS[cliente_id]
            )
        })

    if nombre == "consultar_ultimo_reclamo":
        return json.dumps(
            SOLICITUDES_FICTICIAS[cliente_id],
            ensure_ascii=False
        )

    return json.dumps({
        "error": "herramienta_no_autorizada"
    })
