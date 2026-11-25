# Project Status — OsintFsocietyHunter 2.0

- **Status:** `RELEASE CANDIDATE`
- **Version:** 2.0.0
- **Date:** 2026-11-25
- **Branch:** `feat/advanced-intelligence-platform`
- **Baseline:** `letox4/OsintHunter` v1.1 (MIT)

---

## 1. Executive summary

The repository was audited end-to-end and evolved from a single-user FastAPI/vanilla-JS OSINT app into
a modular local intelligence platform. The work prioritized verifiable capabilities over visual mockups:
persistent jobs, evidence chain of custody, explainable correlation, GEOINT/temporal APIs, optional local
AI, professional reports, SSRF/upload hardening, a real dashboard and a complete rebrand.

All 42 automated tests pass, including a 5,000-node / 10,000-edge correlation performance test.

## 2. Baseline audit (Phase 0)

### Existing strengths
- 49 working OSINT adapters with a simple `Module` contract.
- SQLite persistence, migrations v2, WAL and batched writes.
- Cytoscape graph, Leaflet map, timeline, list, details panel.
- HTML report generation, import/export JSON, CSRF and encrypted keys.
- Identity confidence scoring, alias families and photo hash matching.

### Gaps found
| Area | Finding | Resolution |
|---|---|---|
| Jobs | In-memory only; restart lost progress and events | Persistent `jobs`/`job_events`, replay, resume, interrupted state |
| Evidence | Findings were mutable attributes without chain of custody | Append-only `evidence` ledger + SHA-256 + FTS5 + verification |
| Correlation | Graph existed but no communities/centrality/anomalies/hypotheses | New correlation engine with explainable relations |
| GEOINT | Coordinates scattered in attrs without precision policy | GeoJSON API with precision/provenance and IP disclaimer |
| Temporal | Dates mixed without provenance | Timeline API separating event/publication/collection |
| AI | One verification prompt, no RAG or injection defenses | Multi-agent optional orchestrator + RAG + hardening |
| Reports | Browser-only HTML report | Server-side PDF/HTML/MD/JSON/CSV |
| Sources | No uniform metadata or breaker state | Adapter contract + `/api/adapters` + circuit breakers |
| Security | URL fetch used the raw client; uploads only size-checked | SSRF-safe fetch, magic bytes, ZIP-bomb checks, CSP |
| UI | Single investigative view, brown palette | Rebrand + rail + dashboard/workbenches + responsive states |

## 3. Implemented capabilities

### Core
- SQLite schema v3: evidence, jobs, job_events, FTS5, indexes, foreign keys, WAL.
- Persistent job lifecycle with SSE replay, cancellation and validated resume.
- TTL cache with per-key single-flight; exponential backoff with jitter; circuit breakers.
- Structured JSON logs, `/api/health`, `/api/system/metrics`, resource snapshot, backup, checkpoint.

### Adapters and collection
- Enriched adapter contract: category, capabilities, keys, rate limit, network flag, state, breaker, last run.
- Source Manager with categories and live breaker state.
- Optional external tools: ExifTool metadata, Tesseract OCR (opt-in), Subfinder/Amass subdomains (opt-in).
- Existing 49 adapters preserved and categorized.

### Evidence
- UUID, case/entity, source, method, URL, published/collected dates, SHA-256, canonical content,
  transformations, verification, confidence, notes, version, dedup key.
- Automatic snapshot from findings and manual evidence API.
- Integrity verification and tamper detection, FTS5 search, CSV export.

### Intelligence
- Alias normalization/similarity, shared infrastructure, photo relations, manual relations.
- Communities (Louvain/fallback), degree + PageRank centrality, anomalies.
- Hypotheses with support and contradictions; no automatic identity confirmation.
- GEOINT GeoJSON with exact/street/city/region/approximate precision and provenance.
- Timeline with `event_date`, `published_at`, `collected_at`, export CSV/JSON.

### AI and reporting
- 10 agents: Director, Collector, Identity, Infrastructure, SOCMINT, GEOINT, Document, Temporal,
  Verification, Report Writer.
- Lexical RAG over evidence, strict JSON schema, citation validation, prompt-injection neutralization.
- PDF (own writer), HTML, Markdown, JSON and CSV with the 14 mandatory sections and escaping.

### UI / UX
- Brand: OsintFsocietyHunter, hooded/reticle logo, banner, favicon, v2.0.
- Palette: `#080D16`, `#101927`, `#172437`, `#25374B`, `#FF8A00`, `#00A8FF`, semantic colors.
- Rail navigation, dashboard with real data, evidence workbench, correlation view, AI console,
  report builder, source manager.
- Skeleton loading, empty states, error banners with retry, `aria-current`, focus-visible, responsive
  375/768/1440, reduced-motion support.

### Security
- SSRF: scheme/credentials/port/host/all-IP validation, private/link-local/metadata blocking,
  redirect revalidation.
- Uploads: size, magic bytes, executable rejection, ZIP-bomb ratio/entries.
- CSP, anti-clickjacking, nosniff, referrer policy, permissions policy, request IDs, CSRF, rate limit.
- Keyring migration from legacy service; DPAPI fallback; no secrets in public settings.

### Packaging and docs
- PyInstaller spec and build scripts for Windows/Linux/macOS.
- `osintfsocietyhunter.py` entry point; legacy `osinthunter.py` preserved.
- Diagnostics tool without secrets.
- README (EN/ES/JA), installation, architecture, security, privacy, user guide, developer guide,
  source catalog, troubleshooting, contributing, changelog.

## 4. Verification evidence

| Check | Command | Result |
|---|---|---|
| Syntax | `python -m compileall app` | PASS |
| Tests | `pytest -q` | **42 passed** |
| Performance | `tests/test_performance.py` | 5,000 entities / 10,000 edges · 7.01 s (setup + correlation) |
| Reports | `tests/test_reports.py` | PDF `%PDF-1.4`, 14 sections, escaping |
| Security | `tests/test_security.py` | SSRF, redirect, uploads, headers, CSRF |
| Frontend contract | `tests/test_frontend_contract.py` | rail, views, tokens, responsive rules |
| Dependencies | `pip-audit -r requirements.txt` | See `.factory/SECURITY_AUDIT.md` |
| Browser | Chromium/OpenCode browser | Dashboard, evidence, correlation, AI 503 path, report preview; no console errors |
| Packaging syntax | `bash -n scripts/build_linux.sh scripts/build_macos.sh` | PASS |

### Acceptance criteria

| AC | Status | Evidence |
|---|---|---|
| AC-01 health | PASS | `test_health_and_meta` |
| AC-02 migrations | PASS | `test_migrations_create_platform_tables` |
| AC-03 case/entity graph | PASS | `test_case_entity_graph_roundtrip` |
| AC-04 persistent jobs/resume | PASS | `tests/test_jobs.py` |
| AC-05 isolation/resilience | PASS | `tests/test_resilience.py` |
| AC-06 adapter catalog | PASS | `test_adapters_catalog` |
| AC-07 missing key skipped | PASS | `test_missing_key_is_skipped` |
| AC-08 evidence from finding | PASS | `test_evidence_created_from_finding` |
| AC-09 integrity/tamper | PASS | `test_evidence_integrity_and_tamper` |
| AC-10 dedup/FTS | PASS | `test_evidence_dedup_and_fts` |
| AC-11 correlation contract | PASS | `test_correlation_contract` |
| AC-12 communities/centrality | PASS | `test_communities_centrality_anomalies` |
| AC-13 hypotheses | PASS | `test_hypotheses_have_support_and_contradiction` |
| AC-14 GeoJSON precision | PASS | `test_geojson_precision` |
| AC-15 temporal provenance | PASS | `test_timeline_date_provenance` |
| AC-16 AI optional 503 | PASS | `test_ai_is_optional` |
| AC-17 prompt injection | PASS | `test_prompt_injection_is_neutralized` |
| AC-18 AI schema/citations | PASS | `test_ai_output_schema_and_citations` |
| AC-19 report formats | PASS | `test_all_report_formats` |
| AC-20 report escaping | PASS | `test_all_report_formats` |
| AC-21 dashboard real data | PASS | `test_dashboard_real_data` |
| AC-22 frontend contract | PASS | `test_frontend_contract` |
| AC-23 responsive CSS | PASS | `test_design_tokens_and_responsive_css` |
| AC-24 SSRF blocks | PASS | `test_ssrf_blocks_private_targets` |
| AC-25 redirect revalidation | PASS | `test_redirect_revalidation` |
| AC-26 headers/CSRF | PASS | `test_security_headers_and_csrf` |
| AC-27 upload validation | PASS | `test_upload_validation` |
| AC-28 dependency audit | PASS/DOCUMENTED | `.factory/SECURITY_AUDIT.md` |
| AC-29 performance | PASS | `test_correlation_performance_5k_10k` |
| AC-30 compile/tests | PASS | `compileall` + 42 tests |

## 5. Known limitations and risks

| Risk | Severity | Mitigation / status |
|---|---|---|
| Public sources change, rate-limit or block requests | Medium | Adapter isolation, explicit error states, circuit breakers, manual checks |
| SSRF DNS rebinding race between validation and connect | Low | Immediate revalidation + metadata/private blocking; documented residual risk |
| Keyring unavailable → local file fallback | Low | Warning in logs, masked UI, DPAPI where available |
| PDF writer is text-only (no graphics) | Low | Rich HTML print path; PDF includes all sections |
| External tools not bundled | Low | Optional detection; Python fallbacks; documented installation |
| Map tiles require Internet and reveal IP to OSM | Low | Map optional; documented in PRIVACY.md |
| Remote AI provider receives context/evidence | Medium | Optional; local Ollama recommended; explicit user configuration |
| Legacy `app.js` remains large | Low | Layered `platform.js`, shared state/events; no bundler risk |
| NetworkX optional fallback is simpler | Low | Requirement includes NetworkX; fallback tested indirectly |
| No multiuser/RBAC | Info | Local single-user design; bind 127.0.0.1 |
| Some external tools (Tika server, PyMuPDF) not wired | Low | pypdf/Pillow/olefile cover core metadata; documented as optional future work |

## 6. Architectural decisions

See `ARCHITECTURE.md §8` and `.factory/ARCHITECTURE.md §7`.

## 7. Next steps (post-2.0)

1. Add Tika server and PyMuPDF optional paths for richer OCR/PDF text.
2. Add embedding-based RAG (Ollama embeddings/FAISS) behind the same evidence contract.
3. Add graph storage abstraction if cases exceed ~100k entities.
4. Add signed installers and automatic update channel.
5. Expand provider-specific terms/rate-limit documentation per adapter.
