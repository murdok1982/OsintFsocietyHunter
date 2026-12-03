# ARCHITECTURE GAP ANALYSIS — Objetivo 3.0

## 1. Arquitectura actual (verificada)

```text
FastAPI (app/main.py)
 ├─ engine.py        jobs asyncio + persistencia SQLite
 ├─ modules/*.py     49 adaptadores (Module.meta())
 ├─ security.py      SSRF + subidas + rate limit
 ├─ db.py            SQLite WAL + FTS5 + migraciones v3
 ├─ evidence.py      evidencia + SHA-256 + dedup
 ├─ correlation.py   NetworkX + fallbacks
 ├─ geoint.py        GeoJSON
 ├─ timeline.py      cronología
 ├─ ai.py            10 agentes + validación
 └─ reports.py       HTML/MD/CSV/JSON/PDF
```

## 2. Brechas por motor

| Motor 3.0 | Situación baseline | Brecha | Decisión 3.0 |
| :--- | :--- | :--- | :--- |
| 01 Collection | Registro estático en `REGISTRY` | Sin estados reales ni métricas persistidas | `source_registry.py` + `source_runs` |
| 02 Source Intel | Sin scoring | Sin fiabilidad/independencia explicable | `source_registry.reliability()` |
| 03 Entity Resolution | Similitud ad hoc | Sin candidatos, homónimos ni revisión | `entity_resolution.py` + `entity_candidates` |
| 04 Temporal | Cronología plana | Sin vigencia ni replay | `temporal_intel.py` + `temporal_relations` |
| 05 Graph | Comunidades/centralidad | Sin caminos, grafo temporal, presupuesto | `graph_intel.py` |
| 06 GEOINT | GeoJSON básico | Sin niveles de precisión ni reducción PII | `geoint3.py` |
| 07 CTI | Ausente | Sin STIX/TAXII/MISP/IOC | `cti.py` |
| 08 Infra | DNS/RDAP en módulos | Sin snapshots ni comparación | `infra_intel.py` |
| 09 Footprint | Disperso en módulos | Sin proporcionalidad explícita | Política en `privacy.py` + UI |
| 10 Documents | Parsers en proceso | Sin aislamiento | `doc_guard.py` (subproceso + límites) |
| 11 Evidence | Hash por registro | Sin checkpoints/firmas/manifiesto | `custody.py` |
| 12 Reasoning | Heurísticas | Sin hipótesis formales | `reasoning.py` + `hypotheses` |
| 13 AI Agents | 10 agentes | Sin presupuestos/eventos/16 roles | `agents.py` |
| 14 RAG | FTS simple | Sin chunks, híbrido ni citas | `rag.py` |
| 15 Reporting | 12 secciones | Sin 21 secciones ni paquete reproducible | `reporting3.py` |
| 16 Privacy | Ausente | Sin finalidad/retención/redacción | `privacy.py` |
| 17 Evaluation | Ausente | Sin métricas científicas | `evaluation.py` |
| 18 UI | 6 vistas | Sin workbenches 3.0 | `web/intel.js` |

## 3. Decisiones arquitectónicas

1. **Gateway único de red** (`app/netgate.py`): todo acceso saliente pasa por `NetGateway.request()`. Se fija la IP aprobada mediante transporte HTTP personalizado, se revalidan redirects y se aplican límites por host. `engine.make_client()` usa `follow_redirects=False`.
2. **SQLite sigue siendo la fuente de verdad**: esquema v4 aditivo, migraciones idempotentes, sin pérdida de datos.
3. **Motores como módulos puros y testeables**: funciones sin estado global salvo la DB y configuración; algoritmos con fallback determinista.
4. **API versionada por prefijo** `/api/v3/*` para los motores nuevos, manteniendo `/api/*` existente.
5. **Sin dependencias obligatorias nuevas**: NetworkX ya está; STIX se serializa como JSON conforme; no se añade Redis/PostgreSQL/Kafka.
6. **Firma local**: Ed25519 vía `cryptography` si está disponible; si no, HMAC-SHA256 con clave local y etiqueta explícita del algoritmo. Nunca se afirma autenticidad criptográfica cuando se usa HMAC simétrico.
7. **Privacidad por diseño**: todo campo de evidencia puede redactarse; la reducción de precisión GEOINT es una operación explícita y auditable.

## 4. Contratos de datos nuevos

- `source_runs`, `source_reliability`
- `entity_candidates`
- `temporal_relations`, `graph_snapshots`
- `cti_indicators`, `infra_snapshots`
- `evidence_annotations`, `evidence_checkpoints`, `evidence_signatures`, `evidence_access_log`
- `hypotheses`, `hypothesis_evidence`
- `ai_runs`, `ai_agent_events`, `model_registry`
- `rag_chunks`, `documents`
- `evaluation_runs`, `retention_policies`, `case_access_log`, `audit_events`

## 5. Riesgos de la migración

| Riesgo | Mitigación |
| :--- | :--- |
| Corrupción durante migración | Transacción + backup previo (`db.backup_to`) |
| Bloqueo por tablas grandes | Índices aditivos, `CREATE TABLE IF NOT EXISTS` |
| Regresión de contrato API | Endpoints existentes intactos; nuevos bajo `/api/v3` |
| Coste de grafos grandes | Topes de nodos/aristas + muestreo declarado |
| Firma no disponible | Fallback HMAC etiquetado; estado `degraded` visible |
