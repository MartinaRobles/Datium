
import json
import unicodedata

from modules.dialogue_followups_v2 import (
    resolver_seguimiento
)
from modules.structured_consumption_v2 import (
    presentar_consumo
)


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD", texto.lower().strip()
    )
    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


def enfocar_consumo(texto, metrica):
    """
    Selecciona fragmentos relevantes del informe.

    No recalcula cifras ni inventa valores.
    Si no puede aislar la métrica, lo indica.
    """
    if metrica == "general":
        return texto

    palabras = (
        ("promedio diario", "promedio por dia")
        if metrica == "promedio_diario"
        else ("total mensual", "total del mes")
    )

    lineas = [
        linea.strip()
        for linea in texto.splitlines()
        if any(
            palabra in normalizar(linea)
            for palabra in palabras
        )
    ]

    if not lineas:
        return (
            "Tengo el informe mensual, pero "
            "todavía no puedo aislar con "
            "seguridad esa métrica. "
            "No voy a inventar una cifra."
        )

    # Conservamos las líneas originales:
    # no convertimos números desde el texto.
    return "\n\n".join(lineas[:4])


class ModeloMultiturnoSimulado:

    def responder(self, entrada, contexto):
        """
        Devuelve una respuesta simulada
        con forma similar a Responses API.

        Entrada: historial del turno actual.
        Contexto: memoria confiable en Python.
        """

        usuarios = [
            x for x in entrada
            if x.get("role") == "user"
        ]

        if not usuarios:
            return {
                "output": [],
                "output_text": "No recibí un mensaje."
            }

        texto = normalizar(
            usuarios[-1]["content"]
        )

        # El coordinador agrega los resultados
        # después del último mensaje del usuario.
        indice_usuario = max(
            i for i, x in enumerate(entrada)
            if x.get("role") == "user"
        )

        resultados = [
            x for x in entrada[indice_usuario + 1:]
            if x.get("type") == "function_call_output"
        ]

        # SEGUNDA FASE: respuesta final.
        if resultados:

            try:
                datos = json.loads(
                    resultados[-1]["output"]
                )
            except (ValueError, TypeError):
                datos = {
                    "ok": False,
                    "error": "respuesta_invalida"
                }

            if not datos.get("ok"):
                mensaje = (
                    "No pude completar la consulta "
                    "de forma segura. 💧"
                )

            else:
                nombre = datos["herramienta"]
                contenido = datos["datos"]

                if nombre == "consultar_deuda":
                    monto = contenido[
                        "monto_pendiente_clp"
                    ]
                    mensaje = (
                        "💧 El monto pendiente de "
                        "prueba es "
                        f"**${monto:,.0f} CLP**."
                    )

                elif nombre == "consultar_ultimo_reclamo":
                    if contenido.get("encontrada"):
                        mensaje = (
                            "💧 Tu última solicitud "
                            f"es la **#{contenido['numero']}** "
                            f"y su estado es "
                            f"**{contenido['estado']}**."
                        )
                    else:
                        mensaje = (
                            "No encontré solicitudes "
                            "para este cliente ficticio."
                        )

                
                elif nombre == "consultar_comparacion_consumo":

                    metrica = contexto.get(
                        "metrica_solicitada",
                        "general"
                    )

                    # Si hay cifras estructuradas,
                    # no buscamos números en textos.
                    if "metricas" in contenido:
                        mensaje = presentar_consumo(
                            contenido["metricas"],
                            metrica
                        )

                    else:
                        # Compatibilidad con la
                        # respuesta anterior.
                        mensaje = enfocar_consumo(
                            contenido["texto"],
                            metrica
                        )


                elif nombre == "preparar_borrador_reclamo":
                    if contenido.get("preparado"):
                        mensaje = (
                            "💧 Preparé un borrador "
                            "ficticio. Todavía no se "
                            "ha registrado. Debe "
                            "revisarse y confirmarse "
                            "desde la aplicación."
                        )
                    else:
                        mensaje = (
                            "No pude preparar "
                            "el borrador."
                        )

                else:
                    mensaje = (
                        "La herramienta respondió, "
                        "pero no tengo una presentación "
                        "definida para ese resultado."
                    )

            # Solo podemos ofrecer una aclaración
            # después de obtener una comparación
            # mensual autorizada y correcta.
            if (
                datos.get("ok") is True
                and datos.get("herramienta")
                == "consultar_comparacion_consumo"
                and contexto.get(
                    "metrica_solicitada"
                ) == "general"
                and contexto.get(
                    "v2_tool_borrador"
                ) is None
                and contexto.get(
                    "flujo_reclamo"
                ) is None
                and contexto.get(
                    "borrador_interfaz"
                ) is None
            ):
                contexto["oferta_pendiente"] = (
                    "promedio_diario"
                )

                mensaje += (
                    "\n\nSi quieres, puedo mostrarte "
                    "solo el promedio diario."
                )

            else:
                contexto["oferta_pendiente"] = None

            return {
                "output": [{
                    "type": "message",
                    "role": "assistant",
                    "content": mensaje
                }],
                "output_text": mensaje
            }

        # PRIMERA FASE: decidir herramienta.

        # Resolver expresiones equivalentes
        # y confirmaciones contextuales.
        mensaje_interpretado, uso_oferta = (
            resolver_seguimiento(
                usuarios[-1]["content"],
                contexto
            )
        )

        texto = normalizar(
            mensaje_interpretado
        )

        # La oferta es de un solo uso:
        # cualquier nueva intervención la
        # consume o la descarta.
        contexto["oferta_pendiente"] = None

        if any(x in texto for x in (
            "deuda", "cuanto debo",
            "boleta", "factura"
        )):
            herramienta = "consultar_deuda"
            tema = "facturacion"
            metrica = "general"

        elif any(x in texto for x in (
            "consumo", "litros",
            "promedio diario", "total mensual"
        )) or (
            contexto.get("ultimo_tema") == "consumo"
            and texto.startswith("y el promedio")
        ):
            herramienta = "consultar_comparacion_consumo"
            tema = "consumo"

            if "promedio diario" in texto:
                metrica = "promedio_diario"
            elif "total mensual" in texto:
                metrica = "total_mensual"
            else:
                metrica = "general"

        elif any(x in texto for x in (
            "ultimo reclamo",
            "ultima solicitud",
            "estado de mi reclamo"
        )):
            herramienta = "consultar_ultimo_reclamo"
            tema = "solicitudes"
            metrica = "general"

        elif "simular borrador" in texto:
            herramienta = "preparar_borrador_reclamo"
            tema = "solicitudes"
            metrica = "general"

        
        else:
            mensaje = (
                "En esta simulación puedo consultar "
                "deuda, consumo mensual y último "
                "reclamo. También puedo preparar "
                "un borrador ficticio con la frase "
                "'simular borrador'."
            )

            # Una pregunta sin herramienta no
            # debe conservar ofertas anteriores.
            contexto["oferta_pendiente"] = None

            return {
                "output": [{
                    "type": "message",
                    "role": "assistant",
                    "content": mensaje
                }],
                "output_text": mensaje
            }


            # Ofrecer un seguimiento únicamente
            # después de una consulta mensual
            # completada correctamente.
            if (
                datos.get("ok") is True
                and datos.get("herramienta")
                == "consultar_comparacion_consumo"
                and contexto.get(
                    "metrica_solicitada"
                ) == "general"
            ):
                contexto["oferta_pendiente"] = (
                    "promedio_diario"
                )

                mensaje += (
                    "\n\nSi quieres, puedo mostrarte "
                    "solo el promedio diario."
                )

            else:
                # No conservamos ofertas después
                # de otras consultas o errores.
                contexto["oferta_pendiente"] = None

            return {
                "output": [{
                    "type": "message",
                    "role": "assistant",
                    "content": mensaje
                }],
                "output_text": mensaje
            }

        contexto["ultimo_tema"] = tema
        contexto["metrica_solicitada"] = metrica

        argumentos = {}

        if herramienta == "preparar_borrador_reclamo":
            argumentos = {
                "tipo": "Baja presión",
                "descripcion": (
                    "Baja presión desde esta mañana"
                ),
                "ubicacion": "Sector ficticio de prueba"
            }

        return {
            "output": [{
                "type": "function_call",
                "name": herramienta,
                "arguments": json.dumps(
                    argumentos,
                    ensure_ascii=False
                ),
                "call_id": (
                    "sim_" + str(len(usuarios))
                )
            }],
            "output_text": ""
        }
