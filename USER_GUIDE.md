# User Guide

## 1. Open the platform

Start the app (`start.bat`, `./start.sh`, `python -m app` or the executable). The browser opens at
`http://127.0.0.1:8787`. The **Dashboard** is the landing view.

The top bar lets you select, create, rename, delete and import cases. The left rail is the navigation:

| Rail item | Purpose |
|---|---|
| Panel | Real-time case overview: entities, evidence, sources, engines and activity |
| Grafo | Relationship graph with confidence, alias families and bubbles |
| Entidades | Filterable table of all entities |
| GeoINT | Geographic map with precision-aware layers |
| Tiempo | Timeline with event/publication/collection provenance |
| Evidencias | Evidence workbench with SHA-256 and integrity verification |
| Correlación | Explainable relations, communities, centrality, anomalies and hypotheses |
| IA local | Optional multi-agent analysis over evidence |
| Informes | Generate PDF, HTML, Markdown, JSON or CSV |
| Usuario / Email / Dominio / Infra / Social / Threat | Preset the investigation type and focus the search |
| Documentos | Analyze an image/document (EXIF, GPS, metadata) |
| Fuentes | Adapter catalog, capabilities, keys and breaker state |
| Ajustes | API keys, AI endpoint, limits and language |

## 2. Start an investigation

1. Click **Panel** and use the quick search, or use the left search panel.
2. Type a username, email, phone, full name, domain, IP, URL, hash, crypto wallet, Chilean RUT or plate.
3. Choose the detected input type or leave **Tipo automático**.
4. Choose pivot depth:
   - **Sólo el objetivo**: only the input entity.
   - **+1 salto**: investigate discovered entities one level deeper.
   - **+2 saltos**: two levels (bounded by `max_pivot_entities`).
5. Press **Investigar**. The progress bar shows planned/executed modules; **Cancelar** stops the job
   while preserving partial findings.

A failing or rate-limited source marks its run as `error`/`skipped` and the investigation continues.

## 3. Read the graph

- A node is an entity (username, email, domain, account, location, image, etc.).
- Edges describe observed relationships and their source.
- Select a node to see attributes, links, confidence, signals and evidence.
- Double-click a node to investigate it; double-click a bubble to fold/unfold it.
- Use the toolbar to group by root, platform or alias family, hide low confidence, fit/reorder, or
  export PNG/JSON.
- **Verificar con IA** runs the optional identity verification (separate from the AI console).
- Mark accounts **confirmada** or **descartada** manually; the score never reaches 100 automatically.

## 4. Evidence

Open **Evidencias**:

- Each finding creates an append-only evidence snapshot with a SHA-256 hash.
- Filter by text (FTS5) or verification state.
- **Verificar** recomputes the hash and flags tampering as `disputed`.
- **Añadir evidencia** records a manual source, method, URL, content, notes and confidence.
- **Exportar CSV** downloads the evidence ledger.

Evidence is not deleted when an entity is deleted, preserving the audit trail until the case is deleted.

## 5. Correlation

Open **Correlación** to see:

- candidate relations with method, confidence, explanation and evidence IDs;
- communities and central nodes (PageRank + degree);
- anomalies such as hubs, isolated roots and discarded-but-connected entities;
- hypotheses with support and contradictions.

Remember: a shared alias, domain or photo is a **hypothesis**, not proof of identity. Confirm only with
independent, verifiable evidence.

## 6. GeoINT

Open **GeoINT**. The map shows coordinates from EXIF, IP geolocation, profile locations and geocoding.
Each feature carries:

- `precision`: `exact`, `street`, `city`, `region`, `approximate` or `unknown`;
- `source` and `provenance`;
- `ip_geolocation_is_approximate` and a disclaimer for IP-based coordinates.

Export the layer as GeoJSON with the export endpoint or the UI when available. IP geolocation is never
the exact location of a person.

## 7. Timeline

Open **Tiempo**. Events are grouped and sorted by date, with three distinct date types:

- `event_date`: when the event happened;
- `published_at`: when the source published it;
- `collected_at`: when this platform collected it.

Export CSV or JSON from the API (`/api/cases/{id}/timeline/export`). Dates are parsed only when a known
date field is present; missing dates are shown as unknown, not invented.

## 8. Local AI (optional)

Configure in **Ajustes**:

- Provider: Ollama (default `http://localhost:11434/v1`) or any OpenAI-compatible endpoint.
- Model name (e.g. `llama3.1`).
- Optional API key for a remote provider.

Open **IA local**, choose an agent, write a question and press **Analizar con evidencia**.

The response separates:

- **Hechos**: supported by evidence.
- **Inferencias**: reasoned deductions.
- **Hipótesis**: unconfirmed possibilities.
- **Datos desconocidos**: missing information.
- **Citas**: evidence IDs retrieved by RAG.

The AI is optional. Without configuration the view explains how to enable it; the rest of the platform
continues to work. The AI never confirms identities or executes actions.

## 9. Reports

Open **Informes**:

1. Choose the report type (Identity, Domain, Infrastructure, SOCMINT, GEOINT, Threat, Timeline,
   Document, Executive, Full).
2. Choose format: HTML, PDF, Markdown, JSON or CSV.
3. **Vista previa** renders HTML in a sandboxed frame; **Generar y descargar** downloads the file.

Every report includes cover, executive summary, objective, scope, methodology, sources, evidence,
correlations, timeline, graph/centrality, confidence, limitations, hypotheses, conclusions and annexes.

## 10. Sources and settings

**Fuentes** lists every adapter with category, capabilities, required/optional keys, rate-limit note,
last run and circuit-breaker state. Use the filter to find a source.

**Ajustes**:

- default phone region;
- username sweep timeout and pivot limit;
- Sherlock database and NSFW inclusion;
- AI endpoint/model;
- API keys (stored encrypted; only masked values are shown);
- language (Spanish/English).

## 11. Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+K` | Command palette |
| `?` | Shortcut help |
| `/` | Focus search |
| `1–5` | Graph, list, map, timeline, notes |
| `F` | Fit graph |
| `Supr` | Delete selected nodes (with undo) |
| `Ctrl+clic` | Add/remove node from selection |
| `Shift+arrastrar` | Select an area |
| `Esc` | Close dialog / clear selection |

## 12. Recommended workflow

1. Create a case with a clear objective and scope.
2. Collect from the strongest identifiers first (email, domain, username).
3. Review evidence and confidence; discard homonyms explicitly.
4. Run correlation and look for contradictions, not just confirmations.
5. Verify high-impact findings with independent sources.
6. Add manual evidence for offline/verifiable data.
7. Generate a report and write conclusions that separate facts from hypotheses.
