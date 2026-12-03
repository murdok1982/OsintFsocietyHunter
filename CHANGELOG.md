# Changelog

All notable changes to OsintFsocietyHunter are documented here.

## [3.0.0] — 2026-12-03

### Added — 18 intelligence engines
- Network Security Gateway with pinned IPs, redirect revalidation, response-size and per-host rate limits.
- Source registry with persisted runs, normalized states and explainable reliability scores.
- Entity resolution candidates with homonym risk, contradictions and human-only confirmation.
- Temporal intelligence: validity windows, snapshots, diff, replay and contradiction detection.
- Advanced graph: communities, PageRank, betweenness, paths, shared infrastructure, temporal graph, caps.
- GEOINT precision levels, coordinate reduction, pseudonymization and tolerant comparison.
- CTI: IOC normalization, TLP, lifecycle, STIX 2.1 export/import, MITRE ATT&CK mapping, MISP payload.
- Infrastructure intelligence: DNS, RDAP, Certificate Transparency, TLS inspection and snapshots.
- Isolated document worker with CPU/RAM/time limits; rejects executables, macros, ZIP bombs and XXE.
- Evidence custody: canonical manifests, chained checkpoints, Ed25519/HMAC signatures, append-only
  annotations, access log and reproducible export package.
- Reasoning engine with support/refutation/gaps/biases and heuristic confidence.
- 16-agent local orchestrator with budgets, event log, prompt-injection quarantine and deterministic mode.
- Local hybrid RAG with persistent chunks and verifiable citations.
- Reporting 3.0: 21 sections, HTML/Markdown/JSON/CSV/PDF, custody annex.
- Privacy governance: purpose, legal basis, retention, PII redaction, minimization, verified deletion.
- Scientific evaluation lab: synthetic ground truth, precision/recall/F1/FPR/FNR, Brier score, ECE.
- Command Center UI with 12 workbenches and loading/empty/error states.
- Additive SQLite schema v4 (22 new tables) and `/api/v3` contracts.
- 16 new SDD specifications (`specs/013`–`028`) and 9 baseline audit deliverables.

### Changed
- `engine.make_client()` now uses the governed httpx transport and disables automatic redirects.
- Document uploads accept text/unknown content only through the isolated worker.
- Version bumped to 3.0.0; schema version 4; documentation rewritten to match implementation.

### Security
- Fixed direct `httpx` paths that bypassed SSRF policy.
- Added evidence-set integrity, signing keys outside the database, PII governance and audit trail.
- Added explicit `allow_network=true` requirement for infrastructure queries.

### Known limitations
- Live TAXII/MISP, real OCR and cross-platform packaged binaries are `NOT_VERIFIED` in this environment.
- `pip-audit` results are only claimed when actually executed.
- Heuristic confidence is not a calibrated probability.

## [2.0.0] — 2026-11-25

### Brand and interface
- Complete rebrand from OsintHunter to **OsintFsocietyHunter — Advanced Intelligence Platform**.
- New hooded/reticle logo, favicon, banner and dark cyber-intelligence design tokens.
- New navigation rail: Dashboard, Graph, Entities, GeoINT, Timeline, Evidence, Correlation, AI, Reports,
  Sources, Investigation presets and Settings.
- New dashboard with real counters, source/engine health, activity feed, roots and entity distribution.
- New Evidence Workbench, Correlation view, Local AI console, Reports builder and Source Manager.
- Loading skeletons, empty states, error banners with retry, `aria-current`, focus-visible and responsive
  layout down to 375px.

### Core
- Persistent jobs and SSE event replay across restarts.
- Interrupted job recovery and validated resume.
- Job cancellation with partial findings retained.
- TTL cache with single-flight, exponential backoff with jitter and per-source circuit breakers.
- Structured JSON logging, health, metrics, resource snapshot, backup and maintenance endpoints.

### Adapters
- Enriched adapter contract: category, capabilities, rate limit, network requirement, license, state,
  breaker and last run.
- Catalog endpoint `/api/adapters`.
- Safe HTTP path for user-controlled URLs.

### Intelligence
- Append-only evidence ledger with UUID, canonical content, SHA-256, dedup, versioning, FTS5 and
  integrity verification.
- Correlation engine: alias similarity, shared infrastructure, communities, PageRank centrality,
  anomalies, hypotheses and contradictions.
- GEOINT GeoJSON with precision/provenance and IP-approximation disclaimer.
- Temporal engine separating event, publication and collection dates.

### AI and reporting
- Optional local multi-agent orchestrator with 10 agents, lexical RAG over evidence, prompt-injection
  neutralization and strict output validation.
- Reports in PDF, HTML, Markdown, JSON and CSV with mandatory sections and escaping.
- Built-in PDF writer without commercial dependencies.

### Security
- SSRF policy with DNS resolution, private/link-local/metadata blocking and redirect revalidation.
- Upload validation with magic bytes, executable rejection and ZIP-bomb limits.
- CSP, anti-clickjacking, nosniff, referrer policy, CSRF and rate limiting.
- Keyring migration from the legacy service name; DPAPI fallback.

### Quality
- 42 automated tests: platform, jobs, resilience, evidence, correlation, GEOINT, timeline, AI, reports,
  security, performance and frontend contract.
- 5,000 entities / 10,000 edges correlation budget under 15 seconds.
- Packaging scripts for Windows, Linux and macOS; diagnostics tool.

## [1.1.0] — baseline
- Security hardening, encrypted keys, CSRF, DNS-rebinding protection.
- Scan progress/cancellation, command palette, toasts and undo.
- SQLite migrations, batched writes and import validation.
