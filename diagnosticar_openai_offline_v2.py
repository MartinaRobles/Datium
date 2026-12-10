"""Diagnostico local SIN red y SIN lectura de OPENAI_API_KEY.

No usa el cliente ni efectua solicitudes a OpenAI.
Puede ejecutarse incluso despues de que haya fallado una llamada real.
"""
import importlib.metadata
import os
import ssl
import sys
from pathlib import Path


def diagnosticar(entorno=None):
    env = os.environ if entorno is None else entorno
    versiones = {}
    for nombre in ("openai", "httpx2", "httpx", "certifi", "pydantic"):
        try:
            versiones[nombre] = importlib.metadata.version(nombre)
        except importlib.metadata.PackageNotFoundError:
            versiones[nombre] = "no_instalado"

    variables_proxy = (
        "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
        "http_proxy", "https_proxy", "all_proxy", "no_proxy"
    )
    proxy_presente = any(bool(env.get(clave)) for clave in variables_proxy)
    rutas_certificado = ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")
    certificados_personalizados = any(bool(env.get(k)) for k in rutas_certificado)
    archivo_certificado_invalido = any(
        bool(env.get(k)) and not Path(env[k]).is_file()
        for k in rutas_certificado
    )

    return {
        "python": sys.version.split()[0],
        "sdk": versiones,
        "ssl_backend": ssl.OPENSSL_VERSION.split()[0],
        "proxy_configurado": proxy_presente,
        "certificado_personalizado": certificados_personalizados,
        "ruta_certificado_inexistente": archivo_certificado_invalido,
        "modo_real_habilitado": (
            env.get("AQUAIA_ENABLE_REAL_TEST") == "YES"
            or env.get("AQUAIA_REAL_CHAT_ENABLED") == "YES"
        ),
        "peticiones_realizadas_por_diagnostico": 0,
    }


def main():
    datos = diagnosticar()
    print("AquaIA - revision local sin Internet ni clave API")
    print("Python:", datos["python"])
    for paquete, version in datos["sdk"].items():
        print(paquete + ":", version)
    print("Proxy configurado:", "SI" if datos["proxy_configurado"] else "NO")
    print(
        "Certificados personalizados:",
        "SI" if datos["certificado_personalizado"] else "NO"
    )
    print(
        "Ruta personalizada de certificado inexistente:",
        "SI" if datos["ruta_certificado_inexistente"] else "NO"
    )
    print(
        "Habilitacion de IA real activa:",
        "SI" if datos["modo_real_habilitado"] else "NO"
    )
    print("Solicitudes reales realizadas:", 0)
    print("No imprime secretos, rutas de certificado, valores de proxy ni credenciales.")


if __name__ == "__main__":
    main()
