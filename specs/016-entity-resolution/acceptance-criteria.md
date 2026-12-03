# 016 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-016-01:** Alias idénticos sin identificador fuerte se marcan con riesgo de homónimo.
  - *Verificación:* `tests/test_entity_resolution.py::test_identical_aliases_are_not_confirmed`
- [x] **AC-016-02:** Un identificador fuerte compartido eleva el score.
  - *Verificación:* `tests/test_entity_resolution.py::test_shared_strong_identifier_increases_score`
- [x] **AC-016-03:** Los candidatos se generan y persisten.
  - *Verificación:* `tests/test_entity_resolution.py::test_generate_and_review_candidates`
- [x] **AC-016-04:** Estados inválidos se rechazan.
  - *Verificación:* `tests/test_entity_resolution.py::test_review_rejects_invalid_status`
- [x] **AC-016-05:** La confianza nunca llega a 1.0 automáticamente.
  - *Verificación:* `tests/test_entity_resolution.py::test_identical_aliases_are_not_confirmed`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
