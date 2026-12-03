# OsintFsocietyHunter 3.0

**Advanced Intelligence & Evidence Platform** — estación de investigación OSINT / SOCMINT / GEOINT / CTI,
local-first, que convierte datos públicos en inteligencia estructurada, explicable y vinculada a evidencia.

> **EVIDENCE FIRST · PRIVACY FIRST · LOCAL FIRST · EXPLAINABLE INTELLIGENCE**
>
> Sin servicios cloud obligatorios. Sin telemetría. Sin resultados simulados. La plataforma funciona sin IA.

[English](README.md) · [Arquitectura](ARCHITECTURE.md) · [Seguridad](SECURITY.md) · [Privacidad](PRIVACY.md) · [Changelog](CHANGELOG.md)

---

## Motores 3.0 (verificados)

| Motor | Capacidad | Verificación |
| :--- | :--- | :--- |
| 01–02 Fuentes | 49 adaptadores con estado real y fiabilidad explicable sin popularidad | `tests/test_source_registry.py` |
| 03 Entidades | Candidatos, homónimos, contradicciones y revisión humana | `tests/test_entity_resolution.py` |
| 04 Tiempo | Fechas separadas, vigencia, snapshots, diff y replay | `tests/test_temporal_intel.py` |
| 05 Grafo | Comunidades, PageRank, betweenness, caminos, grafo temporal, topes | `tests/test_graph_intel.py` |
| 06 GEOINT | Precisión, reducción, seudonimización, comparación tolerante | `tests/test_geoint3.py` |
| 07 CTI | IOC, TLP, ciclo de vida, STIX 2.1, MITRE, payload MISP | `tests/test_cti.py` |
| 08 Infraestructura | DNS, RDAP, CT, TLS mediante gateway, snapshots | `tests/test_api_v3.py` |
| 10 Documentos | Worker aislado; rechaza ejecutables, macros, ZIP bomb y XXE | `tests/test_doc_guard.py` |
| 11 Custodia | Manifiestos, checkpoints firmados, anotaciones append-only, paquete | `tests/test_custody.py` |
| 12 Razonamiento | Hipótesis con apoyo, refutación, lagunas, sesgos y confianza heurística | `tests/test_reasoning.py` |
| 13 Agentes | 16 agentes, presupuestos, eventos, anti-inyección, modo determinista | `tests/test_agents.py` |
| 14 RAG | Chunks, búsqueda híbrida FTS5/léxica, citas verificables | `tests/test_rag.py` |
| 15 Informes | 21 secciones, HTML/MD/JSON/CSV/PDF, anexo de custodia | `tests/test_reporting3.py` |
| 16 Privacidad | Finalidad, base, retención, redacción, minimización, borrado verificado | `tests/test_privacy.py` |
| 17 Evaluación | Ground truth sintético, P/R/F1/FPR/FNR, Brier, ECE | `tests/test_evaluation.py` |
| 18 UI | 12 workbenches, estados UX, teclado, responsive | `tests/test_frontend_intel3.py` |
| Seguridad | Gateway único, IP fijada, redirects revalidados, límites | `tests/test_security_gateway.py` |

Trazabilidad completa: [`.factory/AC_TRACEABILITY.md`](.factory/AC_TRACEABILITY.md).
Especificaciones SDD: [`specs/013-…` a `specs/028-…`](specs/).

---

## Inicio rápido

Requisitos: **Python 3.11+** (probado en 3.14), SQLite con FTS5.

```bash
git clone https://github.com/murdok1982/OsintFsocietyHunter.git
cd OsintFsocietyHunter
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app
```

Abre **http://127.0.0.1:8787**. El servidor escucha solo en loopback.

### Pruebas

```bash
pip install -r requirements-dev.txt
python -m compileall app
pytest -q
```

Resultado de esta versión: **156 passed**.

---

## Configuración

| Variable | Uso |
| :--- | :--- |
| `OSINT_DATA_DIR` | Directorio de datos (DB, ajustes, claves) |
| `OSINT_KEYS_DIR` | Directorio de claves de firma (por defecto `DATA_DIR/keys`) |
| `OSINT_DISABLE_KEYRING` | `1` desactiva el keyring del SO |
| `OSINT_KEYRING_SERVICE` | Nombre del servicio en el keyring |
| `OSINT_LOG_LEVEL` | Nivel de log |
| `OSINT_PORT` | Puerto del lanzador (por defecto 8787) |

### Integraciones opcionales

| Integración | Requisito | Estado sin ella |
| :--- | :--- | :--- |
| IA (Ollama / OpenAI-compatible) | `ai_base_url` + `ai_model` | Agentes devuelven salida determinista citada |
| Fuentes con clave | Clave en Ajustes | `NOT_CONFIGURED`, la investigación continúa |
| TAXII/MISP en vivo | Endpoint + credenciales | Payload MISP offline; estado `NOT_CONFIGURED` |
| OCR | Tesseract instalado | Metadatos/texto siguen disponibles; OCR `NOT_CONFIGURED` |
| Firma Ed25519 | `cryptography` instalado | Fallback HMAC-SHA256 etiquetado `degraded` |

---

## Límites explícitos

- Las fuentes públicas pueden fallar, limitar o devolver datos parciales; el estado real se muestra.
- Una coincidencia de alias, foto o infraestructura **nunca** confirma identidad.
- La geolocalización por IP es aproximada y no es la posición de una persona.
- La confianza es heurística salvo que el laboratorio mida calibración.
- TAXII/MISP en vivo, OCR real y binarios empaquetados por SO no se ejecutaron aquí: `NOT_VERIFIED`/`BLOCKED`.
- `pip-audit` solo se declara si se ejecuta y registra su salida.

## Licencia

Ver [LICENSE](LICENSE). Uso exclusivo con datos públicos y autorización legítima.
