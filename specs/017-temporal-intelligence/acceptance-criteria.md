# 017 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-017-01:** Las fechas se conservan por tipo.
  - *Verificación:* `tests/test_temporal_intel.py::test_relation_keeps_date_kinds`
- [x] **AC-017-02:** Vigencia invertida se detecta.
  - *Verificación:* `tests/test_temporal_intel.py::test_contradictions_detected`
- [x] **AC-017-03:** El diff de snapshots identifica altas y bajas.
  - *Verificación:* `tests/test_temporal_intel.py::test_snapshot_diff_and_replay`
- [x] **AC-017-04:** La cronología separa evidencia publicada/recopilada.
  - *Verificación:* `tests/test_temporal_intel.py::test_timeline_separates_evidence_dates`
- [x] **AC-017-05:** Estados temporales inválidos se rechazan.
  - *Verificación:* `tests/test_temporal_intel.py::test_invalid_status_rejected`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
