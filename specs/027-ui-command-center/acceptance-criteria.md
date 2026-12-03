# 027 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-027-01:** El HTML declara los 12 workbenches.
  - *Verificación:* `tests/test_frontend_intel3.py::test_intel_js_contract`
- [x] **AC-027-02:** La navegación es accesible y responsive.
  - *Verificación:* `tests/test_frontend_intel3.py::test_workbench_accessibility`
- [x] **AC-027-03:** No hay paneles con datos ficticios.
  - *Verificación:* `tests/test_frontend_intel3.py::test_no_fake_panels_in_intel`
- [x] **AC-027-04:** El contrato visual mantiene tokens y estados.
  - *Verificación:* `tests/test_frontend_contract.py::test_design_tokens_and_responsive_css`
- [x] **AC-027-05:** El CSS de workbenches es responsive.
  - *Verificación:* `tests/test_frontend_intel3.py::test_responsive_workbench_css`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
