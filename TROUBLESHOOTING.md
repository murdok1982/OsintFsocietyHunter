# Troubleshooting

## The app does not start

**Symptom:** `ModuleNotFoundError`.
- Activate the virtual environment.
- Run `pip install -r requirements.txt`.
- Check `python tools/diagnostics.py`.

**Symptom:** port already in use.
- The app opens the existing instance if `127.0.0.1:8787` is occupied.
- Use another port: `OSINT_PORT=8788 python -m app`.

## Browser shows "Invalid host header"

The server only accepts `127.0.0.1`, `localhost` and configured local hosts. Do not use a LAN IP or a
reverse proxy. If you need a different loopback name, adjust `TrustedHostMiddleware` deliberately and
document the security impact.

## Windows: SmartScreen warning

The executable is unsigned. Use **More info → Run anyway** only if you built it yourself or trust the
artifact. Verify the SHA-256 published with the release.

## API keys are not saved

- On Linux without SecretService/KWallet, keys fall back to `settings.json`.
- Check `python tools/diagnostics.py` for `storage_backend`.
- If you previously used the original OsintHunter, the app migrates keys from the legacy keyring service.
- Never share `data/settings.json`.

## A source always fails

- Open **Fuentes** and inspect the breaker state and last message.
- A rate limit (`429`) or WAF may require waiting or a key.
- The investigation continues; use another source or a manual check.
- Reset a breaker: `POST /api/system/circuit-breakers/reset`.

## Jobs stuck as `running`

After a crash, startup marks orphaned jobs as `interrupted`. If a job was cancelled from another
process, use `POST /api/jobs/{id}/cancel`. Resume with `POST /api/jobs/{id}/resume` if the entity and
module still exist.

## The map is empty

- Locations need coordinates (`_lat`/`_lon`) from EXIF, IP geo, geocoding or profile data.
- OpenStreetMap tiles need Internet; the rest of the app works offline.
- Check that the case has `location`/`image`/`ip` entities with valid coordinates.

## The timeline is empty

Only known date fields are parsed (`Creada`, `Miembro desde`, `Fecha`, `Primer commit`, etc.).
Unknown or ambiguous text is intentionally ignored rather than invented. Add a manual evidence record
with a date if needed.

## AI returns 503

Configure **Ajustes → IA**:
- Ollama: `http://localhost:11434/v1`, model e.g. `llama3.1`.
- Start Ollama with `ollama serve`.
- For a remote OpenAI-compatible provider, set the base URL, model and key.

The rest of the platform does not depend on AI.

## PDF report is plain text

The built-in PDF writer is intentionally lightweight (Helvetica, Latin-1, text sections). For rich
layout, generate HTML and print to PDF from the browser. The PDF still contains all mandatory sections.

## Evidence integrity fails

A hash mismatch means the stored content changed outside the app (database edit, corruption or manual
tampering). The record is marked `disputed`. Restore from a backup if needed.

## Database is locked

The app uses WAL and a busy timeout. Avoid opening the same database with another writer. Close other
tools, retry, or run `POST /api/system/maintenance`.

## Reset / recover

- Backup: `POST /api/system/backup`.
- Data folder: see `python tools/diagnostics.py`.
- A corrupt database can be replaced with a backup; do this only after copying the current file.

## Collect diagnostics for a report

```bash
python tools/diagnostics.py --json > diagnostics.json
pytest -q > tests.log 2>&1
```

Remove case data and personal information before sharing logs.
