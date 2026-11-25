# Changelog

All notable changes to OsintFsocietyHunter are documented here.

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
