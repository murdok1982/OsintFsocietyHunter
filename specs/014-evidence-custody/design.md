# 014 — Design

## Componentes
`app/custody.py` usa Ed25519 si `cryptography` está disponible; si no, HMAC-SHA256 etiquetado. La clave privada vive en `DATA_DIR/keys` con permisos 0600 y nunca se serializa. El manifiesto se calcula recomputando SHA-256 del contenido real. Tablas: `evidence_annotations`, `evidence_checkpoints`, `evidence_signatures`, `evidence_access_log`.

## Flujo
1. El analista actúa sobre el caso abierto (`case_id` validado).
2. El motor calcula y persiste con transacción y auditoría.
3. La API devuelve contrato tipado y explicaciones.
4. La UI muestra loading/empty/error y permite revisión humana.
5. El informe y el paquete de custodia referencian evidencia concreta.

## Persistencia
- Migración aditiva en `app/intel_store.py` (`SCHEMA_V4`).
- Sin borrado de datos existentes; `CREATE TABLE IF NOT EXISTS` e índices nuevos.
- Backup previo disponible vía `POST /api/system/backup`.

## Seguridad
- Validación de `case_id` y pertenencia de recursos.
- CSRF y rate limit globales existentes.
- Sin secretos en respuestas ni en paquetes exportados.
- Contenido externo tratado como dato no confiable.

## Observabilidad
- `audit_events` para operaciones sensibles.
- `source_runs`, `ai_agent_events` y `evaluation_runs` para trazabilidad.
