# 024 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-024-01:** El informe contiene 21 secciones y metadatos 3.0.
  - *Verificación:* `tests/test_reporting3.py::test_report_has_21_sections_and_evidence_refs`
- [x] **AC-024-02:** Markdown incluye riesgos, pasos y custodia.
  - *Verificación:* `tests/test_reporting3.py::test_markdown_contains_material_sections`
- [x] **AC-024-03:** HTML escapa contenido peligroso.
  - *Verificación:* `tests/test_reporting3.py::test_html_escapes_evidence_content`
- [x] **AC-024-04:** Los cinco formatos son válidos.
  - *Verificación:* `tests/test_reporting3.py::test_all_formats`
- [x] **AC-024-05:** No se duplican evidencias.
  - *Verificación:* `tests/test_reporting3.py::test_no_duplicate_evidence_in_report`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
