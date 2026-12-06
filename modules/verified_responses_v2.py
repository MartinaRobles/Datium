
import math
import re


class ResultadoNoVerificable(ValueError):
    pass


HERRAMIENTAS_VERIFICABLES = frozenset({
    "consultar_deuda",
    "consultar_comparacion_consumo",
    "consultar_ultimo_reclamo",
    "preparar_borrador_reclamo",
    "consultar_borrador_reclamo"
})


def formatear_clp(monto):
    """
    Solo acepta numeros finitos,
    no negativos y sin decimales.
    """

    if type(monto) not in (int, float):
        raise ResultadoNoVerificable(
            "Monto no numerico."
        )

    if not math.isfinite(monto):
        raise ResultadoNoVerificable(
            "Monto no finito."
        )

    if (
        monto < 0
        or monto > 1_000_000_000
        or not float(monto).is_integer()
    ):
        raise ResultadoNoVerificable(
            "Monto fuera del rango permitido."
        )

    return f"${int(monto):,}".replace(",", ".") + " CLP"


def parece_confirmacion_operacional(texto):
    """
    Deteccion conservadora de frases
    que aparentan confirmar escrituras.

    No sustituye una auditoria semantica.
    """

    if not isinstance(texto, str):
        return False

    texto = texto.lower()

    patrones = (
        r"(?:reclamo|solicitud|registro)"
        r".{0,60}(?:registrad[oa]|guardad[oa]|cread[oa])",
        r"(?:registrad[oa]|guardad[oa]|cread[oa])"
        r".{0,60}(?:reclamo|solicitud)",
        r"(?:se registro|se guardo)"
        r".{0,50}(?:solicitud|reclamo)"
    )

    return any(
        re.search(patron, texto) is not None
        for patron in patrones
    )


def redactar_resultado_verificado(
    resultados,
    cliente_id_esperado=None
):
    """
    Construye una respuesta usando solo
    resultados autorizados del backend.

    Cada elemento debe tener:
        nombre: nombre de herramienta
        datos: resultado JSON del dispatcher

    Nunca utiliza output_text del modelo.
    """

    if not isinstance(resultados, list) or not resultados:
        raise ResultadoNoVerificable(
            "No hay resultados verificables."
        )

    partes = []

    for item in resultados:

        if not isinstance(item, dict):
            raise ResultadoNoVerificable(
                "Resultado invalido."
            )

        nombre = item.get("nombre")
        respuesta = item.get("datos")

        if nombre not in HERRAMIENTAS_VERIFICABLES:
            raise ResultadoNoVerificable(
                "Herramienta no permitida."
            )

        if not isinstance(respuesta, dict):
            raise ResultadoNoVerificable(
                "Respuesta no estructurada."
            )

        if respuesta.get("ok") is not True:
            raise ResultadoNoVerificable(
                "Operacion no autorizada o fallida."
            )

        # Si el dispatcher identifica la
        # herramienta, debe coincidir.
        nombre_reportado = respuesta.get(
            "herramienta"
        )

        if (
            nombre_reportado is not None
            and nombre_reportado != nombre
        ):
            raise ResultadoNoVerificable(
                "Herramienta inconsistente."
            )

        detalle = respuesta.get("datos", {})

        if not isinstance(detalle, dict):
            raise ResultadoNoVerificable(
                "Datos no estructurados."
            )

        if nombre == "consultar_deuda":

            monto = detalle.get(
                "monto_pendiente_clp"
            )

            if monto is None:
                raise ResultadoNoVerificable(
                    "Monto de deuda ausente."
                )

            partes.append(
                "💳 Tu deuda ficticia pendiente "
                "es de " + formatear_clp(monto) + "."
            )

        
        elif nombre == (
            "consultar_comparacion_consumo"
        ):
            # Importacion local para evitar
            # dependencia circular entre
            # el verificador general y el
            # validador matematico.
            from modules.verified_consumption_v2 import (
                redactar_consumo_verificado
            )

            metricas = detalle.get("metricas")

            if (
                isinstance(metricas, dict)
                and metricas
            ):
                # No se aceptan cifras si falta
                # la identidad autorizada.
                partes.append(
                    redactar_consumo_verificado(
                        metricas,
                        cliente_id_esperado
                    )
                )

            elif (
                metricas is None
                or metricas == {}
            ):
                # Compatibilidad con pruebas
                # antiguas que usan mocks
                # sin datos numericos.
                
                partes.append(
                    "💧 Se obtuvo una comparación "
                    "de consumo sintético mediante "
                    "la herramienta autorizada, "
                    "pero no hay métricas "
                    "verificables para mostrar."
                )


            else:
                raise ResultadoNoVerificable(
                    "Metricas de consumo invalidas."
                )

            # No reconstruimos cifras desde
            # un esquema que no validamos.
            # El modo offline conserva las
            # respuestas numericas detalladas.
            partes.append(
                "💧 Se obtuvo una comparación "
                "de consumo sintético mediante "
                "la herramienta autorizada. "
                "Para consultar los valores "
                "detallados, utiliza el modo "
                "offline de AquaIA."
            )

        elif nombre == "consultar_ultimo_reclamo":

            if detalle.get("encontrada") is False:
                partes.append(
                    "📋 No hay una solicitud "
                    "ficticia disponible."
                )
            else:
                # No mostramos campos libres
                # ni numeros sin validarlos.
                numero = detalle.get("numero")
                estado = detalle.get("estado")

                if (
                    type(numero) is int
                    and 0 < numero <= 1_000_000_000
                    and estado in (
                        "recibida",
                        "en revisión",
                        "pendiente",
                        "resuelta"
                    )
                ):
                    partes.append(
                        f"📋 Solicitud ficticia "
                        f"#{numero}: {estado}."
                    )
                else:
                    partes.append(
                        "📋 Se consultó el estado "
                        "de seguimiento ficticio. "
                        "El detalle no está "
                        "disponible para mostrar."
                    )

        elif nombre == "preparar_borrador_reclamo":

            partes.append(
                "📝 Se preparó un borrador "
                "ficticio. No se ha registrado "
                "ninguna solicitud."
            )

        elif nombre == "consultar_borrador_reclamo":

            partes.append(
                "📝 Se consultó el estado "
                "del borrador ficticio. "
                "Esta operación no registra "
                "solicitudes."
            )

    return "\n\n".join(partes)


def verificar_texto_sin_herramientas(texto):
    """
    Conserva respuestas informativas
    cuando no se ejecutaron herramientas.

    Bloquea afirmaciones evidentes de
    registro sin respaldo operacional.
    """

    if not isinstance(texto, str) or not texto.strip():
        raise ResultadoNoVerificable(
            "Texto final invalido."
        )

    if parece_confirmacion_operacional(texto):
        return (
            "No tengo una confirmación del "
            "backend que permita afirmar "
            "que se registró una solicitud. "
            "Esta demostración no realiza "
            "registros de reclamos."
        )

    return texto
