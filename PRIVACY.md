# Privacy

## Local by design

- The server binds to `127.0.0.1` only.
- Cases, entities, notes, evidence, settings and jobs are stored in a local SQLite database.
- No telemetry, analytics, crash reporting or remote account is used by the application itself.
- API keys are stored in the OS credential store or DPAPI, with a warned file fallback.

## What leaves your machine

Only the requests required by the sources you invoke:

| Feature | Destination | Data sent |
|---|---|---|
| OSINT adapters | Public APIs/websites (crt.sh, RDAP, Wayback, GitHub, etc.) | The entity value being investigated, plus normal HTTP metadata |
| Map | OpenStreetMap tile servers | Tile coordinates and your IP |
| AI (optional) | The endpoint you configure (local Ollama by default) | Case context and selected evidence |
| DNS | Your configured resolver | Domain names being resolved |

If you configure a remote AI provider, the context and evidence excerpts you send leave the machine.
Review that provider's retention policy. For maximum privacy, use local Ollama.

## Data retention

- Nothing is deleted automatically by default.
- Delete a case to remove its entities, edges, runs, evidence and jobs.
- Backups created via the API are stored under `data/backups/`; delete them manually when no longer needed.
- Evidence is append-only while a case exists; this is intentional for chain of custody.

## Third-party content

Public pages and documents may contain personal data. You are responsible for complying with
applicable data-protection law (GDPR, CCPA, local regulations) and each provider's terms of service.
Do not use the platform for harassment, stalking, doxxing or unauthorized surveillance.

## Maps

The map loads tiles from OpenStreetMap. If you need fully offline maps, replace the tile layer with a
local tile server and document the change. The rest of the interface works without the map.

## AI prompt safety

External content is treated as untrusted data. The AI receives it delimited and with instruction-like
patterns neutralized. Despite these controls, model output may still be wrong; never treat AI output
as a confirmed fact.
