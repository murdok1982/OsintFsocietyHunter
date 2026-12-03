# 022 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-022-01:** La búsqueda devuelve evidencia real citada.
  - *Verificación:* `tests/test_rag.py::test_index_and_search_returns_real_citations`
- [x] **AC-022-02:** Las citas ajenas o inexistentes se detectan.
  - *Verificación:* `tests/test_rag.py::test_validate_citations_flags_foreign_and_missing`
- [x] **AC-022-03:** El contexto se marca como no confiable.
  - *Verificación:* `tests/test_rag.py::test_context_for_prompt_marks_untrusted`
- [x] **AC-022-04:** Consultas vacías son seguras.
  - *Verificación:* `tests/test_rag.py::test_empty_query_is_safe`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
