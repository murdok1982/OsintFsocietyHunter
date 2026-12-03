# SYSTEM ARCHITECTURE & DESIGN SYSTEM BLUEPRINT

- **Project Name:** OsintFsocietyHunter — Advanced Intelligence Platform
- **Architecture Status:** `LOCKED`
- **Primary Runtime & Stack:** Python 3.11+ · FastAPI · uvicorn · SQLite (WAL/FTS5) · httpx · AsyncIO · vanilla ES2020 · Cytoscape.js · Leaflet · NetworkX
- **Last Updated By:** `@architect`
- **Baseline:** v1.1 (monolito modular FastAPI + SPA estática empaquetable con PyInstaller)

---

## 1. TECH STACK & PINNED DEPENDENCIES

| Layer | Technology / Package | Version | Purpose & Architectural Justification |
| :--- | :--- | :--- | :--- |
| **Frontend / UI** | HTML5 + CSS tokens + ES2020, Cytoscape, Leaflet | Vendored | Cero build step, arranque offline, compatible PyInstaller |
| **Backend / API** | FastAPI + uvicorn | `>=0.115` / `>=0.30` | API local tipada, SSE para jobs, async nativo |
| **HTTP / Async** | httpx + asyncio | `>=0.27` | Cliente async con límites, timeouts y reintentos controlados |
| **Validation** | Pydantic v2 + validadores propios | `>=2.0` | Frontera de entrada estricta, sin confiar en el cliente |
| **Database** | SQLite WAL + FTS5 | stdlib | Cero servidores, backups consistentes, búsqueda local |
| **Graph analytics** | NetworkX (fallback propio) | `>=3.2` | Comunidades, centralidad, caminos; degradación si falta |
| **DNS / Email** | dnspython, phonenumbers | `>=2.6` / `>=8.13` | Inteligencia de dominio y teléfono sin APIs comerciales |
| **Documents** | Pillow, pypdf, olefile | existentes | Metadatos seguros sin ejecutar contenido |
| **AI (opcional)** | Ollama / OpenAI-compatible | HTTP local | RAG y agentes; nunca bloquea funciones core |
| **Testing & QA** | pytest, pytest-asyncio, coverage | existentes | Unitarias, integración, rendimiento y contrato frontend |
| **Packaging** | PyInstaller | `>=6` | Un ejecutable por plataforma con datos junto al binario |

Dependencias opcionales (no obligatorias): ExifTool, Tesseract, Tika, Amass/Subfinder, Ollama. Se detectan en runtime y se informa su estado en Source Manager.

---

## 2. DIRECTORY & MODULE TOPOLOGY

```text
app/
├── main.py                 # API FastAPI, middleware, endpoints de plataforma
├── engine.py               # Orquestador de jobs, context de módulos, cancelación
├── db.py                   # SQLite, migraciones, FTS5, evidencias, jobs
├── models.py               # Tipos de entidad, normalización, IDs deterministas
├── config.py               # Ajustes, keyring/DPAPI, rutas de datos
├── security.py             # SSRF, validación de archivos, sanitización, rate limit
├── resilience.py           # Backoff+jitter, circuit breaker, métricas
├── cache.py                # TTL cache + single-flight
├── evidence.py             # Servicio de evidencias inmutables y verificación
├── correlation.py          # Resolución, comunidades, centralidad, anomalías, hipótesis
├── geoint.py               # Localizaciones, precisión, GeoJSON
├── timeline.py             # Eventos temporales y procedencia de fechas
├── ai.py                   # Orquestador local, RAG, hardening de prompts
├── reports.py              # JSON/MD/HTML/CSV/PDF
├── metrics.py              # Contadores, health, recursos
├── modules/                # Adaptadores OSINT (contrato Module)
│   ├── base.py             # Contrato + metadatos de adaptador
│   ├── username.py         # Alias, barrido, variantes, perfiles
│   ├── email.py            # MX/SPF/Gravatar/brechas
│   ├── domain.py           # DNS/RDAP/CT/Wayback
│   ├── ip.py               # Geo/ASN/reverse/Shodan
│   ├── documents.py        # Metadatos documentales
│   └── ...                 # people, phone, web, enrich, misc, chile
├── resources/sites.json    # Catálogo de sitios (Sherlock-like, local)
web/
├── index.html              # Shell de plataforma + vistas legacy
├── style.css               # Tokens y layout base
├── platform.css            # Componentes de la consola de inteligencia
├── app.js                  # Lógica legacy (grafo, mapa, cronología, detalles)
├── platform.js             # Navegación, dashboard, evidencias, IA, informes, fuentes
├── i18n*.js                # Traducciones
└── vendor/                 # Cytoscape, Leaflet (offline)
tests/                      # Unitarias, integración, seguridad, performance
specs/                      # Spec-driven development (001..012)
docs/design-reference/      # Referencias visuales (no funcionales)
.factory/                   # Estado de fábrica (SPEC, ARCHITECTURE, TASKS, SECURITY)
```

Regla: ningún archivo nuevo fuera de este árbol sin actualizar primero este documento.

---

## 3. DATA LAYER & SCHEMA CONTRACTS

### Entity: `cases`
| Column | Type | Constraints | Security / Notes |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK AUTOINCREMENT | ID local; validado en cada endpoint |
| `name` | TEXT | NOT NULL | Truncado y escapado en UI |
| `notes` | TEXT | DEFAULT '' | Límite de importación |
| `layout` | TEXT | JSON | Validado como objeto |
| `created`, `updated` | REAL | epoch | Orden de casos |

### Entity: `entities`
| Column | Type | Constraints | Security / Notes |
| :--- | :--- | :--- | :--- |
| `case_id` | INTEGER | PK compuesta | Aislamiento por caso |
| `id` | TEXT | PK compuesta, `<tipo>:<clave>` | Determinista, sin PII extra |
| `type` | TEXT | validado contra `ENTITY_TYPES` | Catálogo cerrado |
| `value` | TEXT | normalizado | Sin ejecución |
| `attrs` | TEXT | JSON | Solo datos; HTML escapado al render |
| `root`, `pivot` | INTEGER | 0/1 | Semántica de investigación |

### Entity: `edges`
| Column | Type | Constraints | Security / Notes |
| :--- | :--- | :--- | :--- |
| `case_id`, `src`, `dst`, `label` | TEXT/INTEGER | PK compuesta | Aristas idempotentes |
| `source` | TEXT | módulo/método | Trazabilidad |

### Entity: `evidence` (migración v3)
| Column | Type | Constraints | Security / Notes |
| :--- | :--- | :--- | :--- |
| `id` | TEXT (UUID4) | PK | Identificador no secuencial |
| `case_id` | INTEGER | FK cases ON DELETE CASCADE | Aislamiento |
| `entity_id` | TEXT | NULLABLE | Entidad relacionada |
| `source`, `method` | TEXT | NOT NULL | Procedencia explícita |
| `url` | TEXT | NULLABLE | Solo http(s); nunca se fetch al render |
| `published_at`, `collected_at` | REAL | epoch | Fechas diferenciadas |
| `sha256` | TEXT | NOT NULL | Integridad del contenido original |
| `content` | TEXT | NOT NULL | Snapshot original inmutable |
| `transforms` | TEXT | JSON array | Normalizaciones aplicadas |
| `verification` | TEXT | `unverified|verified|disputed` | Estado humano/máquina |
| `confidence` | REAL | 0..1 | Calibración explicable |
| `notes` | TEXT | | Observaciones |
| `version` | INTEGER | >=1 | Versionado append-only |
| `dedup_key` | TEXT | UNIQUE(case_id,dedup_key) | Deduplicación determinista |

`evidence_fts` (FTS5) indexa `content`, `source`, `notes` con triggers de sincronización.

### Entity: `jobs` / `job_events` (migración v3)
| Column | Type | Constraints | Security / Notes |
| :--- | :--- | :--- | :--- |
| `id` | TEXT | PK | Hex corto |
| `case_id` | INTEGER | FK cases CASCADE | Aislamiento |
| `kind` | TEXT | `scan|batch|analysis` | Reanudación tipada |
| `status` | TEXT | `running|done|cancelled|error|interrupted` | Estado persistente |
| `payload` | TEXT | JSON | Validado al reanudar |
| `created`, `updated` | REAL | epoch | Recuperación tras reinicio |
| `job_events.seq` | INTEGER | PK compuesta | Replay SSE determinista |

### Entity: `runs`
Se conserva para compatibilidad y auditoría de módulos por entidad.

---

## 4. API & SERVER CONTRACTS

| Method | Endpoint | Input Schema | Success Response | Error Codes |
| :--- | :--- | :--- | :--- | :--- |
| GET | `/api/health` | — | `200 {status, schema, engines, resources}` | `500` |
| GET | `/api/system/metrics` | — | `200` contadores, cache, breakers, recursos | `500` |
| GET | `/api/adapters` | — | `200 {adapters[], categories}` | `500` |
| GET | `/api/cases/{id}/dashboard` | — | `200` métricas reales + actividad | `404` |
| GET | `/api/cases/{id}/jobs` | — | `200` jobs persistentes | `404` |
| POST | `/api/jobs/{id}/resume` | — | `200` job reanudado | `404, 409` |
| GET | `/api/cases/{id}/evidence` | `q`, `verification`, `limit` | `200` evidencias | `404` |
| POST | `/api/cases/{id}/evidence` | `EvidenceIn` | `201` evidencia | `400, 404` |
| POST | `/api/evidence/{id}/verify` | — | `200 {ok, stored, recomputed}` | `404` |
| GET | `/api/cases/{id}/evidence/export` | `format=json|csv` | archivo | `404` |
| GET | `/api/cases/{id}/intelligence` | — | relaciones, comunidades, centralidad, anomalías, hipótesis | `404` |
| GET | `/api/cases/{id}/geoint` | — | GeoJSON FeatureCollection | `404` |
| GET | `/api/cases/{id}/timeline` | — | eventos con procedencia temporal | `404` |
| GET | `/api/cases/{id}/report` | `format=json|md|html|csv|pdf` | archivo | `404, 400` |
| GET | `/api/ai/status` | — | `200 {configured, agents, endpoint}` | `200` |
| POST | `/api/cases/{id}/ai/analyze` | `{agent, question}` | `200` análisis estructurado | `400, 404, 503` |
| GET | `/` | — | HTML con token CSRF | `200` |

Mutaciones: requieren `X-Osint-Token` válido (cookie/meta). Todas las respuestas incluyen `X-Request-ID`.

---

## 5. UI DESIGN SYSTEM (`@ui-artisan` CONTRACT)

- **Aesthetic Personality:** Consola de inteligencia madura: grafito azul noche, jerarquía tipográfica clara, acentos naranja/cian usados con disciplina, superficies elevadas por borde y sombra sutil.
- **Color Tokens (style.css):**
  - `--bg: #080D16` | `--panel: #101927` | `--panel2: #172437`
  - `--border: #25374B` | `--border2: #35506B`
  - `--text: #EAF1FA` | `--muted: #9AAAC0` | `--dim: #6E8199`
  - `--accent: #FF8A00` | `--accent-hi: #FFA733` | `--accent2: #00A8FF`
  - `--ok: #20C997` | `--warn: #FFC857` | `--err: #FF5263`
- **Typography & Rhythm:**
  - Sans: `Inter, "Segoe UI", system-ui`; Display: `Bahnschrift, Inter`; Mono: `"JetBrains Mono", "Cascadia Code", monospace`.
  - Escala espacial 4px, radios 6/10/14, transiciones 150–220ms.
- **Component Standards:**
  - Rail de navegación con iconos + labels, `aria-current="page"`.
  - Cards con borde superior semántico, skeletons con shimmer, empty states con CTA, error banners con retry.
  - Tablas con cabecera sticky, densidad controlada y scroll interno.
  - Navegación responsive: rail colapsable en tablet, bottom nav en móvil.
  - Nunca mostrar datos ficticios: todos los contadores vienen de API.

---

## 6. SECURITY & INFRASTRUCTURE HARDENING

- **Perimeter:** bind `127.0.0.1`, `TrustedHostMiddleware`, validación de `Host` (anti DNS rebinding).
- **CSRF:** token por sesión en `meta[name=osint-token]` + cookie `SameSite=Strict`; comparación `compare_digest` en mutaciones.
- **SSRF:** `app/security.py::assert_public_url` valida esquema, credenciales, puerto, host y **todas** las IPs resueltas; bloquea privadas, loopback, link-local, reservadas, multicast, metadata cloud y hosts internos. Redirecciones se siguen manualmente y se revalidan.
- **Uploads:** límite de bytes, magic bytes, extensión saneada, ZIP bomb ratio/nº entradas, documentos se analizan sin ejecutar contenido.
- **Headers:** CSP (`default-src 'self'`; `img-src 'self' data: https:`; `script-src 'self'`; `style-src 'self' 'unsafe-inline'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy` restrictiva.
- **Secrets:** keyring/DPAPI; settings.json nunca devuelve claves completas; logs sin credenciales.
- **Errors:** handler global devuelve `{detail, request_id}` sin stack traces.
- **AI:** contenido externo delimitado y etiquetado como no confiable; se eliminan instrucciones; salida validada; sin acciones externas.
- **Dependencies:** `pip-audit` en CI local; hallazgos CRITICAL/HIGH bloquean release.

---

## 7. ARCHITECTURAL DECISION RECORDS (ADR) & CIRCUIT BREAKER LOG

- **ADR-001:** Mantener SQLite como almacén único (casos, jobs, evidencias, FTS) para preservar el modelo desktop offline y evitar servicios obligatorios.
- **ADR-002:** Extender el contrato `Module` en lugar de reescribir los 49 adaptadores; compatibilidad total y adopción incremental de `category/capabilities/rate_limit`.
- **ADR-003:** Evidencias append-only con dedup determinista; los datos originales nunca se sobrescriben y las inferencias viven en correlación, no en evidencia.
- **ADR-004:** Correlación con NetworkX cuando está disponible y fallback propio (label propagation/PageRank) para no romper instalaciones mínimas.
- **ADR-005:** PDF generado con escritor propio (texto, Helvetica, Latin-1) para evitar dependencias pesadas o comerciales; HTML sigue siendo la vía de impresión rica.
- **ADR-006:** Frontend sin bundler sobre la SPA existente; nueva capa `platform.js` que reutiliza grafo/mapa/cronología y añade dashboard, evidencias, inteligencia, IA, informes y fuentes.
- **ADR-007:** IA 100% opcional; sin configuración devuelve `503` accionable y el análisis determinista del grafo sigue funcionando.


---

## 9. 3.0 — ADVANCED ENGINE ARCHITECTURE

### 9.1 Capas

```text
UI (web/intel.js, platform.js)
  └─ /api/v3 (app/api_v3.py, Pydantic estricto)
       ├─ netgate.py            salida HTTP única (IP fijada + redirects)
       ├─ source_registry.py    estados + fiabilidad
       ├─ entity_resolution.py  candidatos + revisión
       ├─ temporal_intel.py     vigencia + snapshots + replay
       ├─ graph_intel.py        comunidades/centralidad/caminos
       ├─ geoint3.py            precisión + reducción
       ├─ cti.py                IOC/STIX/TLP/MITRE
       ├─ infra_intel.py        DNS/RDAP/TLS/CT
       ├─ doc_guard.py          subproceso aislado
       ├─ custody.py            checkpoints + firmas
       ├─ reasoning.py          hipótesis + sesgos
       ├─ agents.py            16 agentes + presupuestos
       ├─ rag.py               chunks + citas
       ├─ reporting3.py        21 secciones
       ├─ privacy.py           gobernanza + borrado
       └─ evaluation.py        métricas + calibración
```

### 9.2 Persistencia v4

Tablas añadidas de forma aditiva: `source_runs`, `source_reliability`, `entity_candidates`,
`temporal_relations`, `graph_snapshots`, `cti_indicators`, `infra_snapshots`,
`evidence_annotations`, `evidence_checkpoints`, `evidence_signatures`, `evidence_access_log`,
`hypotheses`, `hypothesis_evidence`, `ai_runs`, `ai_agent_events`, `model_registry`,
`rag_chunks`, `documents`, `evaluation_runs`, `retention_policies`, `case_access_log`, `audit_events`.

Migración: `CURRENT_SCHEMA_VERSION = 4`, ejecutada en transacción; `CREATE TABLE IF NOT EXISTS`;
sin `DROP` ni pérdida de datos.

### 9.3 Contratos de confianza

| Concepto | Regla |
| :--- | :--- |
| Observado | Hecho registrado con evidencia y fuente |
| Inferido | Deducción explicada, no confirmada |
| Hipótesis | Propuesta con apoyo/refutación y lagunas |
| Verificado | Solo por revisión humana explícita |
| Confianza | Heurística etiquetada; calibración solo si el laboratorio la mide |
| Firma | Ed25519 preferente; HMAC etiquetado como degradado |

### 9.4 Aislamiento y límites

- `NetGateway`: 80/443 por defecto, 4 MB por respuesta, rate limit por host.
- Grafos: 20 000 nodos / 60 000 aristas, muestreo de betweenness.
- Documentos: 40 MB, 25 s de worker, 768–900 MB de RAM, 2 000 entradas ZIP.
- IA: presupuesto por agente (2 000–3 000 tokens) y timeout declarado.

### 9.5 Despliegue

Sin servicios externos obligatorios. PyInstaller incluye `web/`, `app/resources`, dependencias
opcionales y `cryptography` si está instalada. La base de datos y las claves viven en `DATA_DIR`,
separadas del bundle.
