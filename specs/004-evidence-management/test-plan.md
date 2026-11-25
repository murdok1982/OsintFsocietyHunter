# Evidence Intelligence & Chain of Custody — Test Plan

## Estrategia

`tests/test_evidence.py`.

## Casos borde

- Entradas vacías, malformadas o excesivas.
- Fuente/IA no disponible.
- Reinicio durante un job.
- Contenido externo hostil (HTML/CSV/prompt injection).
- Permisos y rutas de datos no escribibles.

## Evidencia

Registrar comandos, salida y fecha en `PROJECT_STATUS.md` y `.factory/SECURITY_AUDIT.md` cuando corresponda.
