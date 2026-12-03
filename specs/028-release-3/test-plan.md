# 028 — Test Plan

## Automatizado
- `python -m compileall app`
- `pytest -q`
- `pip-audit -r requirements.txt`

## Casos de borde
- Caso inexistente → `404` controlado.
- Payload inválido → `400`/`422` sin stack trace.
- Recurso de otro caso → rechazo.
- Mutación sin CSRF → `403`.
- Ejecución repetida → idempotencia o duplicado controlado.

## Seguridad
- Sin peticiones de red reales en tests unitarios.
- Dobles de prueba para DNS/TLS/HTTP.
- Verificación de que no se filtran claves ni rutas internas.

## Manual (cuando aplique)
- Revisión visual del workbench en 375/768/1440.
- Navegación por teclado y contraste.
- Exportación y apertura de paquete de evidencias.

## Registro
Los resultados se documentan en `.factory/TEST_COVERAGE_BASELINE.md` y `SECURITY_AUDIT.md`.
