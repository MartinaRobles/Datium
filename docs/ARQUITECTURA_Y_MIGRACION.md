# AquaIA v2 — mapa técnico y consolidación (rama de trabajo)

## Objetivo y prioridades

1. **Integración conversacional REAL con OpenAI** (obligatoria para el producto final).
2. Web demostrativa HTTPS **restringida** con datos sintéticos y control de costos.
3. WhatsApp Business Cloud API reutilizando el mismo backend.
4. Limpieza gradual y pruebas de regresión sin romper la demo offline.

No se ha activado OpenAI ni enviado ninguna solicitud desde esta rama.

## Puntos de entrada existentes

| Uso | Archivo | Estado |
|---|---|---|
| Interfaz local antigua | `chat_app_v2.py` | Conservar hasta migración |
| API local | `api_aquaia_v2.py`, `iniciar_api_demo_v2.py` | Conservar |
| Comparador offline/SDK Mock | `servidor_dual_aquaia_v2.py` | Conservar |
| Web restringida | `web_demo_segura_v2.py` | Solo motor offline |
| Preparación Render | `desplegar_aquaia_v2.py` | Mantener desconectado de OpenAI real |
| Motor offline | `modules/multichannel_engine_v2.py` | Respaldo de demostración |
| Mock de Responses | `modules/openai_sdk_mock_bridge_v2.py` | Solo pruebas |
| Motor de Responses real | `modules/real_conversation_v2.py` | **Nuevo, sin conectar a web** |
| Ensayo real manual | `probar_chat_openai_real_v2.py` | **Nuevo, deshabilitado por defecto** |

## Módulos reutilizados (fuente de verdad)

- `modules/unified_tools_v2.py`: único despachador de herramientas autorizadas.
- `modules/demo_read_tools_v2.py`: deudas/solicitudes sintéticas.
- `modules/demo_consumption_provider_v2.py`: comparaciones ficticias de consumo.
- `modules/verified_responses_v2.py`: redacta exclusivamente desde resultados de herramientas.
- `modules/evidence_guard_v2.py`: bloquea algunas afirmaciones no sustentadas.
- `modules/session_security_v2.py`: impide mezclar clientes ficticios.

El motor real expone **solo tres herramientas de lectura**:
`consultar_deuda`, `consultar_comparacion_consumo` y
`consultar_ultimo_reclamo`. Nunca registra solicitudes ni admite
que el modelo determine el cliente. La identidad del cliente demo es 3.

## Verificación LOCAL sin gastar créditos (Windows PowerShell)

```powershell
python -m unittest discover -s tests -p "test_real_conversation_v2.py" -v
python -m unittest discover -s tests -p "test_*.py" -v
python probar_chat_openai_real_v2.py
```

Se esperan **11 pruebas nuevas**, además de las que ya existían.
El último comando muestra la configuración y **no** envía peticiones.

### Activación futura, solo después de autorización explícita

La ejecución real no forma parte del despliegue web. Solo para una prueba
manual autorizada se necesitarían `OPENAI_API_KEY`,
`AQUAIA_REAL_CHAT_ENABLED=YES`, `AQUAIA_OPENAI_MODE=live` y
`python probar_chat_openai_real_v2.py --live`, más una frase escrita en la
terminal. El ensayo actual ejecuta **un solo turno ficticio**, con hasta **3 peticiones
al SDK** por el posible uso de herramientas. No equivale a una sola
petición facturable: function calling puede requerir más de una petición.
Puede generar cargos. Antes de activarlo, acordar número de solicitudes,
acceso al modelo y presupuesto. No guardar claves en GitHub, logs ni front-end.

`modules/openai_activation_guard_v2.py` sigue bloqueando `live` en
sus rutas históricas. Este nuevo módulo es una implementación separada,
no una sustitución automática de esa barrera.

## Qué hay que limpiar

**No borrar masivamente antes de las pruebas**:

- El repositorio público contiene archivos `__pycache__/` y `*.pyc`
  versionados. `.gitignore` no los elimina retroactivamente.
- Hay bases de datos y respaldos `*.db` versionados, incluso en
  `database/` y `backups/`. Verificar que sean totalmente ficticios.
  Si existieran secretos o datos privados, retirarlos del historial y
  rotar las credenciales correspondientes.
- Coexisten versiones `chat_app`, `chat_app_v2`, respaldos y varios
  puntos de entrada. No moverlos antes de mapear importaciones y ejecución.
- `requirements-demo.txt` contiene únicamente Waitress. Verificar
  dependencias en un entorno limpio antes de desplegar en Render.

**Próximo lote de limpieza propuesto:** inventario de imports, comprobación
de pruebas, extracción de archivos estáticos HTML/CSS/JS y eliminación
controlada de binarios versionados sin modificar la lógica de negocio.

## Despliegue y WhatsApp

No insertar el ejecutor real directamente en `web_demo_segura_v2.py`.
Antes de integrar un modelo real en una web pública: autenticación por
usuario, límite de tokens y presupuesto global, cuotas por usuario,
persistencia de sesiones, secretos del servidor, manejo de latencia,
registros sin PII y observabilidad. Para WhatsApp: webhook verificado,
idempotencia, control por remitente y OTP antes de mostrar datos reales.

**Estado:** integración real preparada y testeable mediante mocks;
no activada, no probada con la clave temporal y no desplegada.
