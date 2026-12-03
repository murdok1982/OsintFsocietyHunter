# 028 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-028-01:** La app reporta 3.0.0 y esquema 4.
  - *Verificación:* `tests/test_api_v3.py::test_health_v3`
- [x] **AC-028-02:** La suite completa pasa.
  - *Verificación:* `pytest -q`
- [x] **AC-028-03:** La migración no pierde datos existentes.
  - *Verificación:* `tests/test_platform.py::test_migrations_create_platform_tables`
- [x] **AC-028-04:** El README documenta variables y ejecución.
  - *Verificación:* `revisión manual documentada`
- [x] **AC-028-05:** El build de producción compila.
  - *Verificación:* `python -m compileall app`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
