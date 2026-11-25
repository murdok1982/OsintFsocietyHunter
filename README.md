<div align="center">

<img src="docs/banner.svg" alt="OsintFsocietyHunter" width="100%">

**🇬🇧 English** · [🇪🇸 Español](README.es.md) · [🇯🇵 日本語](README.ja.md)

<br>

[![Python](https://img.shields.io/badge/Python-3.11+-FF8A00?style=for-the-badge&labelColor=080D16&logo=python&logoColor=FFA733)](https://www.python.org/)
[![Repo](https://img.shields.io/badge/GitHub-murdok1982%2FOsintFsocietyHunter-FF8A00?style=for-the-badge&labelColor=080D16&logo=github)](https://github.com/murdok1982/OsintFsocietyHunter)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-00A8FF?style=for-the-badge&labelColor=080D16&logo=fastapi&logoColor=4FC3FF)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-WAL%20%2B%20FTS5-20C997?style=for-the-badge&labelColor=080D16&logo=sqlite)](https://sqlite.org/)
[![No keys](https://img.shields.io/badge/works_without_API_keys-yes-FFC857?style=for-the-badge&labelColor=080D16)](#optional-api-keys)
[![Local](https://img.shields.io/badge/100%25-local-FF8A00?style=for-the-badge&labelColor=080D16)](#privacy)

### ${\color{#FF8A00}\textsf{DISCOVER · CORRELATE · VERIFY · UNDERSTAND}}$

**Advanced Intelligence Platform** — a local, modular OSINT workstation that turns scattered public data<br>
into structured, verifiable, explainable intelligence. No mandatory paid APIs. No telemetry.

[**🚀 Quick start**](#quick-start) · [**🧩 Modules**](SOURCE_CATALOG.md) · [**🏗️ Architecture**](ARCHITECTURE.md) · [**🔒 Security**](SECURITY.md)

</div>

---

## ✨ What it does

| Capability | What you get |
|---|---|
| **Investigation workspace** | Cases, entities, edges, notes and a live relationship graph with confidence scoring and alias families. |
| **OSINT collection** | Username, email, phone, person, domain, IP, URL, document, image, crypto, Chilean public records and threat intelligence adapters. |
| **Evidence chain of custody** | Append-only evidence records with UUID, SHA-256, source, method, dates, transformations, verification state and confidence. |
| **Correlation engine** | Explainable candidate relations, alias similarity, shared infrastructure, communities, centrality, anomalies, hypotheses and contradictions. Never auto-confirms an identity. |
| **GEOINT** | GeoJSON layers with explicit precision and provenance. IP geolocation is never presented as a person's exact location. |
| **Temporal intelligence** | Separate `event_date`, `published_at` and `collected_at`; timeline filters and CSV/JSON export. |
| **Local AI (optional)** | Ten specialist agents over Ollama / OpenAI-compatible endpoints, RAG grounded in evidence, strict output schema and prompt-injection defenses. |
| **Professional reporting** | PDF, HTML, Markdown, JSON and CSV with methodology, evidence, correlations, timeline, confidence, limitations and hypotheses. |
| **Resilience** | Persistent jobs across restarts, cancellation with partial findings, TTL cache, retries with jitter and per-source circuit breakers. |
| **Security** | SSRF policy with DNS revalidation, upload validation, CSP, CSRF, local-only bind and encrypted API keys. |

## 📸 Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/v2/dashboard.png" alt="Intelligence dashboard"><br><b>◈ Dashboard</b> · real counters, engines and recent activity</td>
    <td width="50%"><img src="docs/screenshots/v2/intelligence.png" alt="Correlation"><br><b>✦ Correlation</b> · explainable relations, communities and hypotheses</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/v2/evidence.png" alt="Evidence workbench"><br><b>▣ Evidence</b> · SHA-256, provenance and integrity verification</td>
    <td><img src="docs/screenshots/v2/sources.png" alt="Source manager"><br><b>▦ Sources</b> · adapter catalog and circuit-breaker state</td>
  </tr>
</table>

> Screenshots use a synthetic demo case with fictional data. They are not a substitute for the functional interface.

## 🚀 Quick start

### Option 1 · Executable (Windows)

1. Build with `build_exe.bat` or download a release artifact.
2. Run `OsintFsocietyHunter.exe`.
3. The browser opens at `http://127.0.0.1:8787`. Create a case and investigate.

Data lives in `data/` next to the executable. If that folder is not writable, the app uses
`%LOCALAPPDATA%\OsintFsocietyHunter\data`.

### Option 2 · From source

```bash
git clone https://github.com/murdok1982/OsintFsocietyHunter.git
cd OsintFsocietyHunter
```

Windows:

```bat
start.bat
```

Linux / macOS:

```bash
./start.sh
# or manually
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

### Build your own executable

```bash
# Windows
build_exe.bat

# Linux
bash scripts/build_linux.sh

# macOS
bash scripts/build_macos.sh
```

Output: `dist/OsintFsocietyHunter` (or `.exe` on Windows). Optional external tools
(ExifTool, Tesseract, Amass, Subfinder, Ollama) are **not bundled**; install them separately
if you want their extra capabilities. The app works without them.

## 🆕 What's new in 2.0

- **Rebrand:** OsintFsocietyHunter — Advanced Intelligence Platform, new visual system, logo and navigation rail.
- **Persistent jobs:** jobs and SSE events survive restarts; interrupted jobs can be resumed when their payload is still valid.
- **Adapter contract:** every source exposes category, capabilities, configuration, rate limits, state, breaker and last run.
- **Evidence ledger:** append-only SQLite evidence with FTS5, SHA-256, deduplication, versioning and integrity verification.
- **Correlation engine:** alias resolution, shared infrastructure, communities, PageRank centrality, anomalies, hypotheses and contradictions.
- **GEOINT + temporal APIs:** GeoJSON with precision/provenance and timelines that keep event/publication/collection dates separate.
- **Local AI:** ten agents, RAG over evidence, structured facts/inferences/hypotheses/unknowns and prompt-injection neutralization.
- **Report server:** PDF/HTML/Markdown/JSON/CSV generation with mandatory methodology and limitations.
- **Security:** SSRF with redirect revalidation, magic-byte validation, ZIP-bomb checks, CSP, request IDs and per-route rate limiting.

## 🛠️ Corrections & hardening in 2.0

These are fixes to concrete problems found in the baseline audit, not only new features:

| Baseline problem | Correction |
|---|---|
| Jobs lived only in memory; a restart lost progress and events | Persistent `jobs` + `job_events`, startup recovery, SSE replay and validated resume |
| Findings were mutable attributes with no chain of custody | Append-only evidence with canonical snapshot, SHA-256, dedup key, version and tamper detection |
| URL fetch used the raw HTTP client | SSRF policy validates scheme, credentials, port, host and every resolved IP; redirects are revalidated |
| Uploads were only size-checked | Magic-byte validation, executable rejection, ZIP-bomb ratio and entry limits |
| Dates were mixed in the timeline | Explicit `event_date` / `published_at` / `collected_at` separation |
| IP geolocation could look like a person's exact position | GEOINT marks IP coordinates as approximate and adds a disclaimer |
| Graph had no communities, centrality or hypotheses | Explainable correlation engine with candidate status and contradictions |
| AI had no RAG or prompt-injection defenses | Untrusted-content delimiters, instruction neutralization, citation validation and strict schema |
| Reports were browser-only HTML | Server-side HTML/PDF/Markdown/JSON/CSV with escaping and mandatory sections |
| Sources had no uniform state | Adapter contract, catalog endpoint, circuit breakers and last-run visibility |
| UI was a single investigation view with a brown palette | Rebranded rail + dashboard + workbenches + responsive states, preserving graph/map/timeline |

## 🖼️ Design references and screenshots

The rebrand was based on the visual references in [`docs/design-reference/`](docs/design-reference/).
They are inspiration only; the product uses real interactive Cytoscape/Leaflet components.

All screenshots in `docs/screenshots/v2/` were captured from a **synthetic demo case** with fictional
names, `.example` domains and documentation IP ranges. No real investigation data is included.

## 🧩 Modules

49 adapters are grouped in [SOURCE_CATALOG.md](SOURCE_CATALOG.md). Highlights:

| Input | Sources |
|---|---|
| **Username** | Detailed profiles, 400+ site sweep, alias variants/families, blocked-check retries, deep GitHub, Wayback profiles, forum mentions, profile reader |
| **Email** | MX/SPF/DMARC, Gravatar, XposedOrNot, HIBP (optional), service registration checks, Hunter.io (optional) |
| **Phone** | Carrier, country, line type, Numverify (optional) |
| **Person** | DuckDuckGo/Bing/Serper/Brave, dorks, Wikidata, academic publications |
| **Domain / URL** | DNS, RDAP/WHOIS, crt.sh subdomains, website analysis, Wayback, VirusTotal/URLScan/abuse.ch (optional) |
| **IP** | Geolocation, Shodan InternetDB, reverse DNS, Shodan/AbuseIPDB/GreyNoise (optional) |
| **Documents** | Wayback/Common Crawl discovery, PDF/Office metadata, authors, RUTs, hashes |
| **Threat** | URLhaus, ThreatFox, MalwareBazaar, IOC normalization |
| **Chile** | RUT, license plates, NIC Chile, InfoProbidad, companies, theses |

## 🔑 Optional API keys

The platform works without any key. Keys only unlock additional sources and are stored in the OS
credential store (keyring) or DPAPI on Windows, with a documented fallback. Configure them in
**Settings**. Sources without a required key are skipped with an actionable message instead of
aborting the investigation.

## 🧪 Quality & tests

```bash
pip install -r requirements-dev.txt
python -m compileall app
pytest -q
pip-audit -r requirements.txt
```

The suite covers startup, migrations, CSRF, jobs/resume, resilience, evidence integrity, correlation,
GEOINT, timeline provenance, AI hardening, report formats, SSRF, uploads, responsive frontend contract
and a 5,000-node / 10,000-edge correlation performance budget.

## 🔒 Privacy

- Everything runs on `127.0.0.1`; no middle servers, no telemetry.
- Cases, evidence and settings stay on your machine.
- Map tiles are loaded from OpenStreetMap only when you open the map (documented in [PRIVACY.md](PRIVACY.md)).
- AI is optional and points to the endpoint you configure (local Ollama by default).

## ⚖️ Responsible use

> [!WARNING]
> OsintFsocietyHunter queries **public sources only**. Use it for legitimate investigation:
> cybersecurity, journalism, identity verification, missing-person searches or auditing your own
> digital footprint. Do not use it to harass, stalk, dox or violate anyone's privacy. Follow local
> data-protection laws and each provider's terms. The authors are not responsible for misuse.

## 📚 Documentation

[INSTALLATION](INSTALLATION.md) · [ARCHITECTURE](ARCHITECTURE.md) · [SECURITY](SECURITY.md) ·
[USER_GUIDE](USER_GUIDE.md) · [DEVELOPER_GUIDE](DEVELOPER_GUIDE.md) · [SOURCE_CATALOG](SOURCE_CATALOG.md) ·
[TROUBLESHOOTING](TROUBLESHOOTING.md) · [PRIVACY](PRIVACY.md) · [CONTRIBUTING](CONTRIBUTING.md) · [CHANGELOG](CHANGELOG.md)

## Attribution

OsintFsocietyHunter is an independent rebrand and architectural evolution of the open-source
[letox4/OsintHunter](https://github.com/letox4/OsintHunter) project (MIT). Original copyright and
license are preserved in [LICENSE](LICENSE). The Fsociety name is used as a thematic identity; this
project is not affiliated with any television production or third-party brand.

<div align="center">

**OSINTFSOCIETYHUNTER** · DISCOVER · CORRELATE · VERIFY · UNDERSTAND

<sub>MIT © 2026 letox4 and OsintFsocietyHunter contributors</sub>

</div>
