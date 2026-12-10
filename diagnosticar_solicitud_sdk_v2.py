"""Dry run of the exact first real AquaIA request with a memory-only HTTP transport.

No API key is read from environment. No network socket is opened.
Requires the official openai SDK and its httpx2 dependency.
"""
import json

from modules.openai_real_once_v2 import construir_solicitud


def comprobar_serializacion_sdk():
    try:
        import httpx2
        from openai import OpenAI
    except ImportError:
        return {"correcto": False, "motivo": "sdk_o_httpx2_no_instalado", "red": 0}

    esperado = construir_solicitud()
    vistos = []

    def responder(request):
        if (
            request.method != "POST"
            or request.url.host != "aquaia.invalid"
            or request.url.path != "/v1/responses"
        ):
            raise AssertionError("Peticion fuera del transporte de prueba")

        datos = json.loads(request.content.decode("utf-8"))
        if any(datos.get(k) != v for k, v in esperado.items()):
            raise AssertionError("La peticion serializada difiere del contrato")
        vistos.append({"metodo": request.method, "ruta": request.url.path})

        return httpx2.Response(
            200,
            request=request,
            json={
                "id": "resp_aquaia_local",
                "object": "response",
                "created_at": 1770000000,
                "status": "completed",
                "model": esperado["model"],
                "output": [{
                    "id": "msg_local",
                    "type": "message",
                    "role": "assistant",
                    "status": "completed",
                    "content": [{
                        "type": "output_text",
                        "text": "Hola, soy AquaIA. Solo utilizo datos ficticios.",
                        "annotations": [],
                    }],
                }],
                "usage": {
                    "input_tokens": 10,
                    "output_tokens": 12,
                    "total_tokens": 22,
                },
            },
        )

    try:
        with httpx2.Client(
            transport=httpx2.MockTransport(responder),
            trust_env=False,
            follow_redirects=False,
        ) as cliente_http:
            with OpenAI(
                api_key="SOLO_PRUEBA_LOCAL_SIN_VALIDEZ",
                base_url="https://aquaia.invalid/v1",
                http_client=cliente_http,
                max_retries=0,
                timeout=10.0,
            ) as sdk:
                respuesta = sdk.responses.create(**esperado)
        valido = (
            respuesta.status == "completed"
            and isinstance(respuesta.output_text, str)
            and "AquaIA" in respuesta.output_text
            and len(vistos) == 1
        )
        return {
            "correcto": valido,
            "motivo": "sdk_serializa_correctamente" if valido else "respuesta_sdk_inesperada",
            "peticiones_interceptadas": len(vistos),
            "red": 0,
        }
    except Exception as error:
        # Never log exception messages: they may contain local paths or secrets.
        return {
            "correcto": False,
            "motivo": "fallo_local_" + type(error).__name__,
            "peticiones_interceptadas": len(vistos),
            "red": 0,
        }


if __name__ == "__main__":
    datos = comprobar_serializacion_sdk()
    print("AquaIA - ensayo SDK 100% en memoria")
    print("Estado:", "OK" if datos["correcto"] else "ERROR")
    print("Motivo:", datos["motivo"])
    print("Peticiones HTTP interceptadas:", datos.get("peticiones_interceptadas", 0))
    print("Conexiones a Internet:", datos["red"])
