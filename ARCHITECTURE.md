# Architecture

## 1. Overview

OsintFsocietyHunter is a local monolith with clear module boundaries:

```mermaid
flowchart LR
    UI[SPA: HTML/CSS/ES2020<br/>Cytoscape · Leaflet] -->|JSON + SSE| API[FastAPI<br/>CSRF · CSP · request IDs]
    API --> ENGINE[Async Engine<br/>jobs · breakers · cache]
    ENGINE --> ADAPTERS[49 OSINT Adapters]
    API --> EVIDENCE[Evidence Ledger]
    API --> CORR[Correlation Engine]
    API --> GEO[GEOINT]
    API --> TIME[Temporal Engine]
    API --> AI[Optional Local AI]
    API --> REPORT[Report Generator]
    ENGINE --> DB[(SQLite WAL + FTS5)]
    EVIDENCE --> DB
    ADAPTERS -->|public sources| NET[Internet]
    AI -->|Ollama / compatible| LLM[Local or user-selected endpoint]
```

**Core principles**

- Local-only bind: no telemetry, no middle server.
- A failing source never aborts the investigation.
- Evidence is append-only; inferences live outside evidence.
- Correlations are candidates; only a human verifies identities.
- AI is optional; the platform is fully useful without it.

## 2. Directory map

```text
app/
├── main.py            FastAPI routes, middleware, platform endpoints
├── engine.py          Job orchestration, module execution, cancellation
├── db.py              SQLite, migrations v3, FTS5, evidence/jobs storage
├── config.py          Settings, keyring/DPAPI, app identity
├── models.py          Entity types, normalization, deterministic IDs
├── security.py        SSRF, upload validation, sanitization, rate limiter
├── resilience.py      Circuit breakers, exponential backoff + jitter
├── cache.py           TTL cache with per-key single-flight
├── metrics.py         Counters, timings, resources, JSON logging
├── evidence.py        Chain of custody, SHA-256, dedup, export
├── correlation.py     Alias/infrastructure correlation, communities, hypotheses
├── geoint.py          Coordinates, precision, GeoJSON
├── timeline.py        Temporal extraction and provenance
├── ai.py              Agents, RAG, prompt hardening, output validation
├── reports.py         JSON/MD/HTML/CSV/PDF renderers
└── modules/           OSINT adapters (contract: base.Module)
web/
├── index.html         Platform shell + legacy investigation views
├── style.css          Design tokens and base layout
├── platform.css       Rail, dashboard, workbenches, responsive states
├── app.js             Graph/map/timeline/details legacy logic
├── platform.js        Navigation and new workbenches
└── vendor/            Cytoscape and Leaflet (offline)
tests/                 Unit, integration, security, performance, frontend contract
specs/                 Spec-driven development (001–012)
.factory/              Factory state and audit
```

## 3. Data model

### Cases and entities

- `cases(id, name, notes, layout, created, updated)`
- `entities(case_id, id, type, value, attrs, root, pivot, created)`
  - `id = "<type>:<normalized-value>"`, deterministic and deduplicating.
  - `attrs` is JSON; rich data is merged without silently replacing lists.
- `edges(case_id, src, dst, label, source)` — idempotent relationships.
- `runs(...)` — audit of every adapter execution per entity.

### Evidence (v3)

```text
evidence(
  id UUID PK, case_id FK, entity_id, source, method, url,
  published_at, collected_at, sha256, content, transforms,
  verification, confidence, notes, version, dedup_key UNIQUE(case_id,dedup_key)
)
```

- `content` is a canonical JSON snapshot of the finding.
- `sha256` covers the exact content string; verification recomputes it.
- `dedup_key` combines case, entity, source, method and content hash.
- `version` increments per entity/source/method chain.
- `evidence_fts` indexes content/source/notes with triggers.

### Jobs (v3)

```text
jobs(id, case_id, kind, status, payload, error, created, updated)
job_events(job_id, seq, payload, created)
```

States: `running → done | cancelled | error | interrupted`. On startup, orphaned `running` jobs
become `interrupted`. Resume reconstructs the task only if the case/entity/module still exists.

## 4. Execution flow

1. A scan creates a persistent job with a payload and emits `job_started`.
2. The engine builds a module list for the entity type.
3. Each module runs under `asyncio.wait_for(timeout)` and a circuit breaker.
4. Findings go through `Context.add/enrich`:
   - upsert entity + edge in a transaction;
   - emit SSE events;
   - record an evidence snapshot on creation/enrichment.
5. New pivot entities feed the next depth level (bounded by `max_pivot_entities`).
6. Analysis scores identities and applies perceptual photo matching.
7. The job emits `done` and persists its final state.

Cancellation preserves partial findings and persists a `cancelled` job.

## 5. Correlation

Inputs: entities, edges, evidence IDs.

1. Normalize observed edges into semantic relation types.
2. Compare username aliases (transliteration, leet, repeated chars, prefix).
3. Detect shared infrastructure (domain/IP/ASN/email/phone).
4. Compute communities (NetworkX Louvain, fallback label propagation).
5. Compute degree and PageRank centrality.
6. Detect anomalies: hubs, isolated roots, discarded-but-connected nodes.
7. Generate hypotheses with support and contradiction references.

Every relation carries method, confidence, explanation, sources, evidence and verification state.
`status` is `candidate` unless the edge was created manually by the analyst.

## 6. Frontend

- `app.js` owns the legacy graph, map, timeline, list and details panel.
- `platform.js` owns the navigation rail and the new workbenches.
- Both share `S` (case state) and dispatch `osint:case`, `osint:refresh`, `osint:data` events.
- Design tokens live in `style.css`; components and responsive rules in `platform.css`.
- No bundler, no external scripts, no CDN: the UI works offline (except map tiles and OSINT requests).

## 7. Security boundaries

| Boundary | Control |
|---|---|
| Browser → API | Host validation, CSRF token, rate limit, CSP |
| API → SQLite | Parameterized SQL, per-case filters, transactions |
| API → Internet | SSRF policy with DNS resolution and redirect revalidation |
| Uploads | Size, magic bytes, executable rejection, ZIP-bomb ratio |
| External content → AI | Delimited as untrusted data, instructions neutralized, citations validated |
| Secrets | keyring/DPAPI, masked public settings, no secrets in logs |

## 8. Architectural decisions

- **ADR-001:** SQLite as the single store (cases, evidence, jobs, FTS) to keep desktop/offline operation.
- **ADR-002:** Extend the existing `Module` contract rather than rewriting 49 adapters.
- **ADR-003:** Evidence append-only; inferences are correlation output, never evidence mutation.
- **ADR-004:** NetworkX when available, pure-Python fallback otherwise.
- **ADR-005:** Own PDF writer to avoid heavy/commercial dependencies; HTML remains the rich print path.
- **ADR-006:** Layer `platform.js` over the existing SPA instead of a risky full rewrite.
- **ADR-007:** AI optional with a 503 when unconfigured; deterministic analysis always available.


---

## 3.0 architecture update

The 3.0 release adds 18 engine modules while preserving the existing FastAPI + SQLite + vanilla JS stack.
All outbound HTTP is routed through `app/netgate.py` (pinned-IP transport). Persistence is extended with an
additive schema v4 (`app/intel_store.py`), and new contracts are exposed under `/api/v3` (`app/api_v3.py`).

```text
Browser → FastAPI (main.py, api_v3.py) → engines → SQLite v4
                                  ↘ NetGateway (sole egress) → public sources
```

Key invariants:

1. **Evidence first:** observations, inferences, hypotheses and verified facts are separate states.
2. **No automatic identity confirmation:** alias/photo/infrastructure matches are candidates only.
3. **Explainability:** every relation, score and hypothesis carries a rationale and evidence references.
4. **Privacy first:** purpose/retention per case, redaction, precision reduction, verified deletion.
5. **Local first:** no mandatory cloud, no telemetry, deterministic behavior without AI.
6. **Security by design:** single egress policy, isolated parsers, CSRF, CSP, local signing keys.

Detailed engine specifications live in `specs/013-…`–`specs/028-…`. The audited AS-IS/TO-BE analysis is in
`.factory/ARCHITECTURE_GAP_ANALYSIS.md`.
