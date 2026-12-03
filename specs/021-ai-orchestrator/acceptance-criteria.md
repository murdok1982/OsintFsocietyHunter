# 021 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-021-01:** Existen 16 agentes con límites y prohibiciones.
  - *Verificación:* `tests/test_agents.py::test_sixteen_agents_declared_with_limits`
- [x] **AC-021-02:** La inyección se detecta y neutraliza.
  - *Verificación:* `tests/test_agents.py::test_injection_is_neutralized_and_audited`
- [x] **AC-021-03:** Sin IA la salida es determinista y cita evidencia real.
  - *Verificación:* `tests/test_agents.py::test_deterministic_run_without_ai`
- [x] **AC-021-04:** Las citas inventadas se rechazan.
  - *Verificación:* `tests/test_agents.py::test_validate_output_rejects_invented_citation`
- [x] **AC-021-05:** Los presupuestos se aplican.
  - *Verificación:* `tests/test_agents.py::test_budget_exceeded`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
