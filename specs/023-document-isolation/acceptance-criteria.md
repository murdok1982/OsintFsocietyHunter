# 023 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-023-01:** DOCX extrae texto y metadatos.
  - *Verificación:* `tests/test_doc_guard.py::test_inspect_docx_extracts_text_and_metadata`
- [x] **AC-023-02:** Ejecutables y macros se rechazan.
  - *Verificación:* `tests/test_doc_guard.py::test_reject_executable`
- [x] **AC-023-03:** ZIP bombs se rechazan.
  - *Verificación:* `tests/test_doc_guard.py::test_reject_zip_bomb`
- [x] **AC-023-04:** XXE se rechaza.
  - *Verificación:* `tests/test_doc_guard.py::test_reject_xxe`
- [x] **AC-023-05:** Texto plano se analiza sin OCR simulado.
  - *Verificación:* `tests/test_doc_guard.py::test_text_file_is_analyzed`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
