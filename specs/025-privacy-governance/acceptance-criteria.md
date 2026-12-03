# 025 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-025-01:** La política se guarda y valida.
  - *Verificación:* `tests/test_privacy.py::test_policy_roundtrip`
- [x] **AC-025-02:** Valores inválidos se rechazan.
  - *Verificación:* `tests/test_privacy.py::test_invalid_policy_rejected`
- [x] **AC-025-03:** La redacción elimina email, teléfono, RUT e IP.
  - *Verificación:* `tests/test_privacy.py::test_redaction_counts_and_removes_pii`
- [x] **AC-025-04:** La exportación minimizada no contiene PII.
  - *Verificación:* `tests/test_privacy.py::test_scan_and_minimize_export`
- [x] **AC-025-05:** El borrado exige confirmación y verifica el resultado.
  - *Verificación:* `tests/test_privacy.py::test_delete_requires_confirmation_and_is_verified`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
