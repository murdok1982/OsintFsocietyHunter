# 023 — Design

## Componentes
`app/doc_worker.py` y `app/doc_guard.py`. En POSIX se aplican `resource.setrlimit`; en otros SO se mantiene el aislamiento por subproceso y timeout. El worker no importa FastAPI ni DB.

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
