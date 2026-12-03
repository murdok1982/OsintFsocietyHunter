# Security Policy

OsintFsocietyHunter is a local desktop application that queries public sources. It is not a
multi-tenant service. The threat model focuses on a local browser, untrusted content returned by
public sources, user-supplied URLs and files, and optional local/remote AI.

## Supported versions

| Version | Supported |
|---|---|
| 3.x | Yes |
| 2.x | Security fixes only on request |
| 1.x | Unsupported |

## Reporting a vulnerability

Do not open a public issue for a vulnerability that could expose users. Send a private report with:

- affected version and file/endpoint;
- reproduction steps and payload;
- impact and suggested remediation;
- whether the issue requires a malicious case/import or a hostile external source.

Acknowledgment target: 72 hours. A fix or mitigation plan target: 10 working days.

## Controls implemented

### Network / SSRF

- `assert_public_url` validates scheme, credentials, port, host and **all resolved IPs**.
- Blocks loopback, private, link-local, reserved, multicast, unspecified, CGNAT, metadata IPs and
  internal hostnames.
- Only `http`/`https` and web ports (80/443/8080/8443) are allowed for untrusted URLs.
- `safe_get` follows redirects manually and revalidates every hop.
- Residual risk: DNS rebinding between validation and connection is reduced by immediate
  revalidation, but a determined attacker with control of DNS could still race. Do not import
  untrusted cases and scan them on a host with sensitive internal services.

### Uploads

- Size limits at the endpoint and in the validator.
- Real type detection with magic bytes; executables are rejected.
- ZIP bomb protection: entry count, expanded size and compression ratio.
- Documents are parsed with Pillow/pypdf/olefile; no macros, scripts or active content are executed.

### Web

- Server binds to `127.0.0.1`; `TrustedHostMiddleware` validates `Host`.
- CSRF token per session in `X-Osint-Token`, compared with `compare_digest`.
- CSP, `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`,
  `Permissions-Policy`, `Cross-Origin-Opener-Policy`.
- Request IDs on every response; unhandled errors return a generic message and request ID.
- Rate limiting on mutating API calls.

### Secrets

- keyring (Windows Credential Manager / SecretService / macOS Keychain) with DPAPI fallback.
- If neither is available, keys fall back to `settings.json` with the current user's permissions and
  a warning in logs. Use `OSINT_DISABLE_KEYRING=1` only for controlled testing.
- Public settings expose only `set` and a masked value.

### AI

- Prompt-injection defenses: untrusted content is delimited, prefixed as `DATA:`, and instruction
  patterns are neutralized.
- The system prompt forbids executing instructions from content and inventing sources.
- Output is schema-validated; citations must match existing evidence IDs.
- No autonomous external actions, no tool execution by the model.

### Responsible use

The platform does **not** implement credential theft, authentication bypass, CAPTCHA circumvention,
account access or covert surveillance. Active network checks are optional and should only target
assets you are authorized to test.

## Security testing

```bash
pytest -q tests/test_security.py
pytest -q
pip-audit -r requirements.txt
python -m compileall app
```

See `.factory/SECURITY_AUDIT.md` for the current adversarial audit, findings and remediation proof.


## 3.0 security architecture

- **Single egress gateway** (`app/netgate.py`): scheme/host/port validation, resolution of all addresses,
  connection pinned to an approved IP, TLS SNI preserved, manual redirect revalidation, 4 MB response cap,
  per-host rate limit. All modules use the governed httpx transport.
- **Evidence custody** (`app/custody.py`): canonical manifests, chained checkpoints, Ed25519 signatures
  (HMAC-SHA256 fallback), signing keys outside SQLite with `0600` permissions, append-only annotations.
  A hash alone is not presented as proof of authenticity.
- **Document isolation** (`app/doc_guard.py`, `app/doc_worker.py`): separate process, POSIX rlimits,
  25 s timeout, ZIP-bomb/XXE/macro/executable rejection, no active content execution.
- **AI safety** (`app/agents.py`, `app/rag.py`, `app/ai.py`): untrusted content quarantine, injection
  neutralization and logging, token/time budgets, schema validation, citation existence checks, no external
  actions, no secret access, no evidence mutation.
- **Privacy** (`app/privacy.py`): per-case purpose/legal basis/retention, deterministic PII redaction,
  minimization, verified deletion and access logs.
- **Local perimeter**: loopback bind, Host validation, CSRF token on mutations, CSP, `X-Frame-Options: DENY`,
  no-store API cache, rate limiting.

### Verified controls

```bash
pytest tests/test_security.py tests/test_security_gateway.py tests/test_custody.py        tests/test_doc_guard.py tests/test_privacy.py tests/test_agents.py
```

### Residual risks

- Public content may contain malicious instructions: it is treated as data, never as instructions.
- HMAC fallback provides integrity but not non-repudiation.
- Third-party APIs change limits and terms; the source catalog exposes their real state.
- Local models can hallucinate; outputs are schema-checked and citations must exist.
