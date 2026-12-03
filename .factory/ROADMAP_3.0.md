# ROADMAP 3.0 — Ejecución por fases

| Fase | Alcance | Entregable verificable | Estado |
| :--- | :--- | :--- | :--- |
| 0 | Baseline audit | 9 documentos en `.factory/` | `[x]` |
| 1 | Security foundation | `app/netgate.py`, tests SSRF/rebinding | `[x]` |
| 2 | Evidence trust | `app/custody.py`, checkpoints y firmas | `[x]` |
| 3 | Source intelligence | `app/source_registry.py`, estados reales | `[x]` |
| 4 | Entity resolution | `app/entity_resolution.py`, candidatos | `[x]` |
| 5 | Temporal graph | `app/temporal_intel.py`, replay | `[x]` |
| 6 | Reasoning | `app/reasoning.py`, hipótesis | `[x]` |
| 7 | CTI | `app/cti.py`, STIX 2.1 / IOC | `[x]` |
| 8 | GEOINT | `app/geoint3.py`, precisión | `[x]` |
| 9 | Local AI multi-agent | `app/agents.py`, `app/rag.py` | `[x]` |
| 10 | Document intelligence | `app/doc_guard.py` | `[x]` |
| 11 | Reporting 3.0 | `app/reporting3.py`, 21 secciones | `[x]` |
| 12 | Privacy & governance | `app/privacy.py` | `[x]` |
| 13 | Scientific evaluation | `app/evaluation.py` | `[x]` |
| 14 | UI command center | `web/intel.js`, CSS, workbenches | `[x]` |
| 15 | Release 3.0 | README, CHANGELOG, packaging, auditoría | `[x]` |

## Orden de dependencias

```text
0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11 → 12 → 13 → 14 → 15
                └──────────────┴──────────────┘
                      (4,5,6 pueden paralelizarse)
```

## Decisiones diferidas

- TAXII/MISP en vivo: requieren endpoint y credenciales del usuario → se implementan como conector
  configurable y quedan `NOT_VERIFIED` sin credenciales.
- Embeddings locales: dependencia opcional; el RAG funciona con FTS5 + ranking léxico.
- OCR: dependencia opcional (`tesseract`); se detecta y se marca `NOT_CONFIGURED` si falta.
- Firma Ed25519: depende de `cryptography`; fallback HMAC documentado.

## Criterio de salida

Todos los AC de `.factory/SPEC.md` verificados, `pytest -q` verde, build de producción limpio,
`SECURITY_AUDIT.md` sin CRITICAL/HIGH abiertos y README reproducible.
