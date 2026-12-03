# 026 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-026-01:** Las métricas binarias coinciden con valores conocidos.
  - *Verificación:* `tests/test_evaluation.py::test_binary_metrics_known_values`
- [x] **AC-026-02:** FPR y FNR se calculan correctamente.
  - *Verificación:* `tests/test_evaluation.py::test_false_positive_rate`
- [x] **AC-026-03:** ECE es 0 con calibración perfecta.
  - *Verificación:* `tests/test_evaluation.py::test_calibration_ece`
- [x] **AC-026-04:** La evaluación de entidades reporta limitaciones.
  - *Verificación:* `tests/test_evaluation.py::test_entity_resolution_synthetic_has_labels_and_metrics`
- [x] **AC-026-05:** Las ejecuciones se persisten.
  - *Verificación:* `tests/test_evaluation.py::test_run_all_persists`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
