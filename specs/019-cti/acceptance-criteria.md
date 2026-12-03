# 019 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-019-01:** IOC válidos se normalizan y los inválidos se rechazan.
  - *Verificación:* `tests/test_cti.py::test_normalize_iocs`
- [x] **AC-019-02:** El ciclo de vida marca expirados.
  - *Verificación:* `tests/test_cti.py::test_upsert_and_lifecycle`
- [x] **AC-019-03:** El roundtrip STIX conserva valor y TLP.
  - *Verificación:* `tests/test_cti.py::test_stix_roundtrip`
- [x] **AC-019-04:** Bundles inválidos se rechazan.
  - *Verificación:* `tests/test_cti.py::test_stix_rejects_invalid_bundle`
- [x] **AC-019-05:** MITRE y MISP se generan sin conexión.
  - *Verificación:* `tests/test_cti.py::test_misp_payload_and_mitre`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
