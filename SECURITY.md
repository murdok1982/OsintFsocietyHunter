# Security Policy

OsintFsocietyHunter is a local desktop application that queries public sources. It is not a
multi-tenant service. The threat model focuses on a local browser, untrusted content returned by
public sources, user-supplied URLs and files, and optional local/remote AI.

## Supported versions

| Version | Supported |
|---|---|
| 2.x | Yes |
| 1.x | Security fixes only on request |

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
