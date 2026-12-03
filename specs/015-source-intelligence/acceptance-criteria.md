# 015 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-015-01:** El catálogo devuelve 49 adaptadores con estado normalizado.
  - *Verificación:* `tests/test_source_registry.py::test_catalog_has_all_adapters_with_real_states`
- [x] **AC-015-02:** Sin ejecuciones el estado no es AVAILABLE.
  - *Verificación:* `tests/test_source_registry.py::test_state_not_checked_without_runs`
- [x] **AC-015-03:** Fallos repetidos degradan y luego marcan ERROR.
  - *Verificación:* `tests/test_source_registry.py::test_failures_degrade_then_error`
- [x] **AC-015-04:** El score explica pesos y excluye datos ausentes.
  - *Verificación:* `tests/test_source_registry.py::test_reliability_score_explained_not_popularity`
- [x] **AC-015-05:** La cobertura distingue completadas, fallidas y no ejecutadas.
  - *Verificación:* `tests/test_source_registry.py::test_coverage_report`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
