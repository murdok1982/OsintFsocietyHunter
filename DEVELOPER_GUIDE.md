# Developer Guide

## 1. Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m app --no-browser
```

Useful environment variables:

```bash
OSINT_DATA_DIR=/tmp/ofh-data
OSINT_DISABLE_KEYRING=1
OSINT_LOG_LEVEL=DEBUG
OSINT_PORT=8788
```

## 2. Run and test

```bash
python -m compileall app
pytest -q
pytest -q tests/test_security.py
pytest -q tests/test_performance.py
coverage run -m pytest && coverage report
```

The test suite uses a temporary `OSINT_DATA_DIR`, so it never touches your real case database.

## 3. Backend modules

### Engine (`app/engine.py`)

- `Job` persists each event (`db.add_job_event`) and final status.
- `_run_module` wraps adapters with timeout, metrics and a circuit breaker.
- `Context` exposes `add`, `enrich`, `get_json`, `safe_get`, `key` and `require_key`.
- Cancellation is cooperative via `asyncio.Task.cancel`; partial findings are kept.
- `resume_job` validates the original payload before restarting.

### Adapter contract (`app/modules/base.py`)

Required metadata: `name`, `title`, `description`, `inputs`.
Recommended metadata: `category`, `capabilities`, `keys`, `optional_keys`, `sources`, `rate_limit`,
`timeout`, `license`, `requires_network`.
Behavior: `run(ctx)` must use `ctx.add`/`ctx.enrich` and may raise `Skip` for non-applicable inputs.

### Database (`app/db.py`)

- Schema version 3. Migrations are linear and idempotent.
- WAL, `foreign_keys=ON`, `busy_timeout`.
- Use `db.batch()` for multi-write operations.
- Never interpolate user values into SQL; use parameters.
- Evidence and jobs are case-scoped.

### Security (`app/security.py`)

- `assert_public_url` and `safe_get` are mandatory for user-controlled URLs.
- `validate_upload` enforces size, magic bytes and ZIP-bomb limits.
- `sanitize_filename`, `sanitize_text` and `RateLimiter` are shared helpers.

### Resilience (`app/resilience.py`)

- `CircuitBreaker` opens after N failures, half-opens after cooldown.
- `retry_async` implements exponential backoff with multiplicative jitter.

### AI (`app/ai.py`)

- Agents are declarative; add one to `AGENTS`.
- `retrieve_evidence` is lexical RAG; replace it with embeddings if desired.
- `neutralize_untrusted` and `validate_ai_output` are security-critical; keep tests green.
- Never give the model tool access or external actions.

## 4. API surface

Key endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | DB/schema/engines/resources |
| GET | `/api/adapters` | Adapter catalog and breaker state |
| GET | `/api/cases/{id}/dashboard` | Dashboard counters and activity |
| GET | `/api/cases/{id}/jobs` | Persistent jobs |
| POST | `/api/jobs/{id}/resume` | Resume interrupted job |
| GET/POST | `/api/cases/{id}/evidence` | List/create evidence |
| POST | `/api/evidence/{id}/verify` | Recompute SHA-256 |
| GET | `/api/cases/{id}/intelligence` | Correlation payload |
| GET | `/api/cases/{id}/geoint` | GeoJSON |
| GET | `/api/cases/{id}/timeline` | Temporal events |
| GET | `/api/cases/{id}/report?format=` | Report download |
| GET | `/api/ai/status` | AI configuration and agents |
| POST | `/api/cases/{id}/ai/analyze` | Agent analysis |

Mutating requests require `X-Osint-Token` from the `meta[name=osint-token]` tag.

## 5. Frontend architecture

- `web/app.js`: legacy investigation state (`S`), graph, map, timeline, list, details.
- `web/platform.js`: rail, dashboard, evidence, correlation, AI, reports, sources.
- Events: `osint:case`, `osint:refresh`, `osint:data`.
- `esc()` must wrap any dynamic text inserted into HTML.
- Use `platform-view` class and `body.platform-focus` for new full-width views.
- Design tokens: see `style.css`; responsive rules: see `platform.css`.

## 6. Adding a database migration

1. Increment `CURRENT_SCHEMA_VERSION`.
2. Add an `if ver < N:` block in `DB._migrate`.
3. Create tables/indexes/triggers idempotently.
4. Add a test in `tests/test_platform.py` that asserts the new tables/columns.
5. Never delete existing user data silently; migrate or copy it.

## 7. Release checklist

- [ ] `python -m compileall app`
- [ ] `pytest -q`
- [ ] `pip-audit -r requirements.txt`
- [ ] Update `CHANGELOG.md` and `PROJECT_STATUS.md`
- [ ] Update `.factory/TASKS.md` and `.factory/SECURITY_AUDIT.md`
- [ ] Build at least one platform artifact
- [ ] Verify clean install in a fresh venv
- [ ] Confirm `0 CRITICAL` and `0 HIGH` open findings
