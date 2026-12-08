<!-- MRDK-README-NOTICE -->
> **MuRDoK · Aviso comercial** — Licencia detectada: **MIT**.  
> Para licencias comerciales, soporte, despliegue privado o autorización: **gustavolobatoclara@gmail.com** · **+34 744 641 369**.  
> Fork: la licencia y los derechos del upstream prevalecen; MuRDoK solo licencia sus aportaciones originales.  
> Este aviso no sustituye la licencia del repositorio ni los derechos de terceros.

---

# OsintFsocietyHunter 3.0

**Advanced Intelligence & Evidence Platform** — a local-first OSINT / SOCMINT / GEOINT / CTI investigation
workstation that turns public data into structured, evidence-linked, explainable intelligence.

> **EVIDENCE FIRST · PRIVACY FIRST · LOCAL FIRST · EXPLAINABLE INTELLIGENCE**
>
> No mandatory cloud services. No telemetry. No simulated results. The platform remains useful without AI.

[Español](README.es.md) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md) · [Privacy](PRIVACY.md) · [Changelog](CHANGELOG.md)

---

## What 3.0 adds

| Engine | Capability | Verified by |
| :--- | :--- | :--- |
| 01–02 Sources | 49 adapters with real states (`AVAILABLE`, `DEGRADED`, `NOT_CONFIGURED`…) and an explainable reliability score that never uses popularity | `tests/test_source_registry.py` |
| 03 Entity resolution | Persistent candidates, homonym risk, contradictions, human review only | `tests/test_entity_resolution.py` |
| 04 Temporal | event/published/observed/collected dates, validity windows, snapshots, diff, replay | `tests/test_temporal_intel.py` |
| 05 Graph | communities, PageRank, betweenness, paths, temporal graph, weak-edge warning, size caps | `tests/test_graph_intel.py` |
| 06 GEOINT | precision levels, coordinate reduction, pseudonymization, tolerance-based comparison | `tests/test_geoint3.py` |
| 07 CTI | IOC normalization, TLP, lifecycle, STIX 2.1 export/import, MITRE mapping, MISP payload | `tests/test_cti.py` |
| 08 Infrastructure | DNS, RDAP, Certificate Transparency, TLS inspection through the gateway, snapshots | `tests/test_api_v3.py` |
| 10 Documents | isolated worker with CPU/RAM/time limits; rejects executables, macros, ZIP bombs, XXE | `tests/test_doc_guard.py` |
| 11 Evidence custody | canonical manifests, chained checkpoints, Ed25519/HMAC signatures, append-only annotations, reproducible package | `tests/test_custody.py` |
| 12 Reasoning | hypotheses with supporting/contradicting evidence, gaps, biases, heuristic confidence | `tests/test_reasoning.py` |
| 13 AI orchestrator | 16 agents, budgets, event log, prompt-injection quarantine, deterministic mode without AI | `tests/test_agents.py` |
| 14 RAG | persistent chunks, hybrid FTS5/lexical search, verifiable citations | `tests/test_rag.py` |
| 15 Reporting | 21 sections, HTML/Markdown/JSON/CSV/PDF, evidence references, custody annex | `tests/test_reporting3.py` |
| 16 Privacy | purpose, legal basis, retention, PII redaction, minimization, verified deletion, access log | `tests/test_privacy.py` |
| 17 Evaluation | synthetic ground truth, precision/recall/F1/FPR/FNR, Brier score, ECE calibration | `tests/test_evaluation.py` |
| 18 Command Center | 12 workbenches, loading/empty/error states, keyboard navigation, responsive layout | `tests/test_frontend_intel3.py` |
| Security | single Network Security Gateway with pinned IPs, redirect revalidation, size/rate limits | `tests/test_security_gateway.py` |

The full acceptance criteria map is in [`.factory/AC_TRACEABILITY.md`](.factory/AC_TRACEABILITY.md).
Specifications for each engine are under [`specs/013-…` to `specs/028-…`](specs/).

---

## Quick start

Requirements: **Python 3.11+** (tested on 3.14), SQLite with FTS5 (standard on CPython builds).

```bash
git clone https://github.com/murdok1982/OsintFsocietyHunter.git
cd OsintFsocietyHunter
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows: .venv\Scripts\activate

pip install -r requirements.txt
python -m app
```

Open **http://127.0.0.1:8787** (the launcher prints the exact URL). The server binds to loopback only.

Optional desktop launchers: `start.sh` / `start.bat`. Packaging: `python -m PyInstaller osintfsocietyhunter.spec`.

### Tests

```bash
pip install -r requirements-dev.txt
python -m compileall app
pytest -q
```

Expected in this release: **156 passed**.

---

## Configuration

Settings are stored in `DATA_DIR/settings.json`; API keys use the OS keyring or DPAPI when available.

| Variable | Purpose |
| :--- | :--- |
| `OSINT_DATA_DIR` | Override the data directory (DB, settings, keys) |
| `OSINT_KEYS_DIR` | Override the signing-key directory (default `DATA_DIR/keys`) |
| `OSINT_DISABLE_KEYRING` | `1` to disable the OS keyring in tests |
| `OSINT_KEYRING_SERVICE` | Keyring service name |
| `OSINT_LOG_LEVEL` | Log level (`WARNING` in tests) |

### Optional integrations

| Integration | Requirement | State without it |
| :--- | :--- | :--- |
| AI (Ollama / OpenAI-compatible) | `ai_base_url` + `ai_model` | Agents return deterministic, evidence-cited output |
| API-key sources (Shodan, VirusTotal, HIBP…) | Key in Settings | Adapter shows `NOT_CONFIGURED`, investigation continues |
| TAXII/MISP live connector | Endpoint + credentials | MISP payload export works offline; live state `NOT_CONFIGURED` |
| OCR | Tesseract installed | Document metadata/text extraction still works; OCR reported `NOT_CONFIGURED` |
| Ed25519 signatures | `cryptography` installed | HMAC-SHA256 fallback, explicitly labelled `degraded` |

---

## Security model (summary)

- One outbound gateway (`app/netgate.py`): scheme/host/port/allow-list validation, DNS resolution of **all**
  addresses, TCP connection pinned to an approved IP, TLS SNI preserved, manual redirect revalidation,
  response-size and per-host rate limits.
- CSRF token on every state-changing API call, Host validation, CSP, `X-Frame-Options: DENY`, no-store API cache.
- Uploads: real MIME detection, size caps, ZIP-bomb checks; document parsing runs in a separate process with
  `RLIMIT_CPU/AS/FSIZE/NOFILE` on POSIX, 25 s timeout, no macros/scripts/active content.
- Evidence: immutable originals, SHA-256 per record, canonical manifests, chained signed checkpoints,
  append-only annotations, access log, signing keys stored outside the database with `0600` permissions.
- AI: content is quarantined as untrusted data, injection patterns are neutralized and logged, budgets enforced,
  output schema validated, citations must reference existing evidence, no external actions, no secret access.
- Import/export: imported investigations do not trigger network access automatically; infra endpoints require
  `allow_network=true`.

See [SECURITY.md](SECURITY.md) and [`.factory/SECURITY_AUDIT.md`](.factory/SECURITY_AUDIT.md).

---

## Project layout

```text
app/
  main.py            FastAPI app, existing /api endpoints, security middleware
  api_v3.py          /api/v3 contracts for the 3.0 engines
  netgate.py         Network Security Gateway
  source_registry.py source states + reliability
  entity_resolution.py
  temporal_intel.py
  graph_intel.py
  geoint3.py
  cti.py
  infra_intel.py
  doc_guard.py       + doc_worker.py (isolated parser)
  custody.py
  reasoning.py
  agents.py
  rag.py
  reporting3.py
  privacy.py
  evaluation.py
  intel_store.py     additive schema v4 + helpers
  modules/           49 OSINT adapters
web/                 static UI (platform.js + intel.js workbenches)
tests/               pytest suite (156 tests)
specs/               001–028 SDD specifications
.factory/            audit, architecture, roadmap, traceability
```

---

## Limitations (explicit)

- Sources are public and may be unavailable, rate-limited or incomplete; adapter state reflects this.
- Alias, photo or shared-infrastructure matches never confirm identity. Verification is human.
- IP geolocation is approximate and is never presented as a person's physical position.
- Heuristic confidence is labelled as such; only the evaluation lab measures calibration.
- Live TAXII/MISP, real OCR and cross-platform packaged binaries were **not** executed in this environment and are
  marked `NOT_VERIFIED` / `BLOCKED`, not "working".
- `pip-audit` results are only claimed when the command is actually run and logged.

## License

See [LICENSE](LICENSE). Use only with public data and legitimate authorization.
