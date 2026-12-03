# TEST COVERAGE BASELINE

## 1. Suite baseline (commit `b8ac713`)

| Archivo | Casos | Área |
| :--- | :--- | :--- |
| `tests/test_platform.py` | 5 | Health, migraciones, CRUD, catálogo, dashboard |
| `tests/test_jobs.py` | 4 | Jobs, eventos, reanudación |
| `tests/test_evidence.py` | 4 | Evidencia, integridad, dedup, FTS |
| `tests/test_intelligence.py` | 3 | Correlación, comunidades, hipótesis |
| `tests/test_geo_timeline.py` | 3 | GeoJSON, cronología, export |
| `tests/test_ai.py` | 3 | IA opcional, injection, esquema |
| `tests/test_reports.py` | 2 | Formatos, escapado |
| `tests/test_security.py` | 6 | SSRF, redirects, cabeceras, uploads |
| `tests/test_resilience.py` | 4 | Backoff, breakers, claves ausentes |
| `tests/test_performance.py` | 1 | Grafo sintético |
| `tests/test_frontend_contract.py` | 2 | Contrato HTML/CSS |

**Total baseline:** ~37 casos (los archivos contienen funciones parametrizadas).

## 2. Cobertura por motor 3.0

| Motor | Archivo de test | Estado |
| :--- | :--- | :--- |
| 01/02 Sources | `tests/test_source_registry.py` | NUEVO |
| 03 Entity resolution | `tests/test_entity_resolution.py` | NUEVO |
| 04 Temporal | `tests/test_temporal_intel.py` | NUEVO |
| 05 Graph | `tests/test_graph_intel.py` | NUEVO |
| 06 GEOINT | `tests/test_geoint3.py` | NUEVO |
| 07 CTI | `tests/test_cti.py` | NUEVO |
| 08 Infrastructure | `tests/test_infra_intel.py` | NUEVO (sin red real) |
| 10 Documents | `tests/test_doc_guard.py` | NUEVO |
| 11 Custody | `tests/test_custody.py` | NUEVO |
| 12 Reasoning | `tests/test_reasoning.py` | NUEVO |
| 13 Agents | `tests/test_agents.py` | NUEVO |
| 14 RAG | `tests/test_rag.py` | NUEVO |
| 15 Reporting | `tests/test_reporting3.py` | NUEVO |
| 16 Privacy | `tests/test_privacy.py` | NUEVO |
| 17 Evaluation | `tests/test_evaluation.py` | NUEVO |
| 18 API/UI | `tests/test_api_v3.py`, `tests/test_frontend_contract.py` | AMPLIADO |
| Red | `tests/test_security_gateway.py` | NUEVO |

## 3. Reglas de evidencia

1. Ningún test se marca PASS sin ejecutarse.
2. Los tests de red no realizan peticiones externas reales; usan dobles de prueba.
3. Los tests de rendimiento declaran tamaño de dataset y presupuesto.
4. Las integraciones sin credenciales quedan `NOT_VERIFIED`, no `VERIFIED`.
5. La trazabilidad AC → test se mantiene en `.factory/AC_TRACEABILITY.md`.

## 4. Comando de verificación

```bash
python -m compileall app
pytest -q
```
