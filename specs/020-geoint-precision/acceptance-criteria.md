# 020 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-020-01:** La exportación reduce precisión y declara metros.
  - *Verificación:* `tests/test_geoint3.py::test_export_reduces_precision_and_flags_ip`
- [x] **AC-020-02:** La seudonimización elimina etiquetas identificativas.
  - *Verificación:* `tests/test_geoint3.py::test_pseudonymize_removes_identity`
- [x] **AC-020-03:** La comparación es tolerante, no concluyente.
  - *Verificación:* `tests/test_geoint3.py::test_compare_locations_is_tolerant_not_conclusive`
- [x] **AC-020-04:** Se listan capas y datos sensibles.
  - *Verificación:* `tests/test_geoint3.py::test_layers_and_sensitive_summary`
- [x] **AC-020-05:** Niveles inválidos se rechazan.
  - *Verificación:* `tests/test_geoint3.py::test_invalid_precision_rejected`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
