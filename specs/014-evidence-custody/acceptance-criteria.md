# 014 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-014-01:** Un checkpoint verifica root, firma y enlace con el anterior.
  - *Verificación:* `tests/test_custody.py::test_checkpoint_chain_and_signature`
- [x] **AC-014-02:** Alterar el contenido marca `tampered_since_checkpoint`.
  - *Verificación:* `tests/test_custody.py::test_tamper_detected`
- [x] **AC-014-03:** Las anotaciones no modifican content ni sha256.
  - *Verificación:* `tests/test_custody.py::test_annotations_do_not_mutate_original`
- [x] **AC-014-04:** El paquete exporta manifiesto y firma sin clave privada.
  - *Verificación:* `tests/test_custody.py::test_export_package_includes_manifest_not_private_key`
- [x] **AC-014-05:** Los accesos quedan registrados.
  - *Verificación:* `tests/test_custody.py::test_access_log`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
