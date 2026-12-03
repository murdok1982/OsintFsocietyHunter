# EVIDENCE INTEGRITY REVIEW — Cadena de custodia 3.0

## 1. Modelo baseline (v2)

- Registro `evidence` con `id` UUID, `case_id`, `entity_id`, `source`, `method`, `url`, `published_at`, `collected_at`, `sha256`, `content` canónico, `transforms`, `verification`, `confidence`, `notes`, `version`, `dedup_key`.
- `sha256` se calcula sobre JSON canónico (`sort_keys`, sin espacios).
- `verify_evidence()` recomputa y marca `disputed` si difiere.
- Export CSV con todos los metadatos.

## 2. Brechas identificadas

| ID | Brecha | Impacto | Severidad |
| :--- | :--- | :--- | :--- |
| EV-01 | No hay manifiesto del conjunto de evidencias | No se puede demostrar integridad global | HIGH |
| EV-02 | No hay checkpoints encadenados | No hay historia verificable de snapshots | HIGH |
| EV-03 | No hay firmas | El hash por sí solo no prueba autoría | HIGH |
| EV-04 | Anotaciones del analista se mezclan con `notes` | Se modifica metadato del original | MEDIUM |
| EV-05 | No hay registro de accesos | Sin trazabilidad de consulta | MEDIUM |
| EV-06 | No hay paquete de exportación reproducible | Informes no auditables extremo a extremo | HIGH |

## 3. Diseño 3.0

```text
evidence (inmutable: content + sha256)
  ├── evidence_annotations   (append-only, autor, fecha)
  ├── evidence_access_log    (quién consultó/exportó y cuándo)
  └── evidence_signatures    (firma por evidencia, opcional)

evidence_checkpoints (cadena)
  seq=1  root_hash=H(manifest_1)  prev_hash=GENESIS  signature=...
  seq=2  root_hash=H(manifest_2)  prev_hash=root_hash_1  signature=...
```

### Manifiesto canónico
Para cada checkpoint se construye una lista ordenada de `[evidence_id, sha256, version, collected_at]`,
se serializa de forma canónica y se calcula `root_hash = SHA-256(manifest)`.

### Firma
- Si `cryptography` está disponible: **Ed25519**, clave privada en `DATA_DIR/keys/` con permisos `0600`, separada de la DB.
- Si no: **HMAC-SHA256** con clave local; el registro indica `alg: hmac-sha256` y el estado global `degraded`.
- `verify_checkpoint()` comprueba: hash recomputado, `prev_hash`, firma y orden de secuencia.

### Qué NO se afirma
- Un SHA-256 aislado no prueba autenticidad ni autoría.
- HMAC no es no-repudio.
- Un checkpoint firmado prueba integridad del conjunto desde el momento de la firma, no la veracidad de la fuente.

## 4. Controles verificables

| Control | Test |
| :--- | :--- |
| Alteración de contenido detectada | `tests/test_custody.py::test_tamper_detected` |
| Checkpoint encadenado correcto | `tests/test_custody.py::test_checkpoint_chain` |
| Firma verificable | `tests/test_custody.py::test_signature_verify` |
| Anotaciones no modifican original | `tests/test_custody.py::test_annotations_do_not_mutate` |
| Paquete reproducible con manifiesto | `tests/test_custody.py::test_export_package` |
| Acceso registrado | `tests/test_custody.py::test_access_log` |

## 5. Estado

`APPROVED` para entrega local con las limitaciones explícitas arriba. La clave privada nunca se serializa
en la base de datos ni en el paquete exportado.
