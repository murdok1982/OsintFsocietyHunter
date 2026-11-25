# OSINT Collection Engine & Adapter Contract — Test Plan

## Estrategia

`tests/test_platform.py::test_adapters_catalog`, `tests/test_resilience.py::test_missing_key_is_skipped`.

## Casos borde

- Entradas vacías, malformadas o excesivas.
- Fuente/IA no disponible.
- Reinicio durante un job.
- Contenido externo hostil (HTML/CSV/prompt injection).
- Permisos y rutas de datos no escribibles.

## Evidencia

Registrar comandos, salida y fecha en `PROJECT_STATUS.md` y `.factory/SECURITY_AUDIT.md` cuando corresponda.
