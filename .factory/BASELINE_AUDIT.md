# BASELINE AUDIT — OsintFsocietyHunter 2.0 → 3.0

- **Fecha de auditoría:** 2026-12-03
- **Commit base:** `b8ac713`
- **Auditor:** `@principal-architect` / `@appsec-redteam`
- **Método:** lectura estática del repositorio, inventario de rutas, ejecución de la suite existente, revisión de contratos y pruebas de seguridad reproducibles.

## 1. Inventario real del repositorio

| Área | Evidencia | Estado |
| :--- | :--- | :--- |
| Backend | `app/main.py` (941 LOC), FastAPI 0.115, Pydantic v2 | Operativo |
| Persistencia | `app/db.py` (798 LOC), SQLite WAL, FTS5, esquema v3 | Operativo |
| Adaptadores | `app/modules/*.py`, 49 módulos registrados, `Module.meta()` | Parcial |
| Motor | `app/engine.py` (468 LOC), jobs persistentes, cancelación, reanudación | Operativo |
| Evidencias | `app/evidence.py`, SHA-256, dedup, FTS | Parcial (sin checkpoints/firmas) |
| Correlación | `app/correlation.py`, NetworkX + fallbacks | Operativo |
| GEOINT | `app/geoint.py`, `app/exif.py` | Parcial (sin niveles de precisión) |
| Temporal | `app/timeline.py` | Parcial (sin vigencia de relaciones) |
| IA | `app/ai.py`, 10 agentes, validación de esquema | Parcial |
| Informes | `app/reports.py`, HTML/MD/CSV/JSON/PDF | Operativo (12 secciones) |
| Frontend | `web/app.js` 2310 LOC + `web/platform.js` 680 LOC | Operativo |
| Pruebas | 11 archivos, ~85 casos | Operativo |

## 2. Hallazgos principales

### AUD-01 — Rutas HTTP no gobernadas por la política central
- **Ubicación:** `app/engine.py:26` (`make_client` con `follow_redirects=True`), `app/engine.py:164` (`Context.get_json` usa `self.http.get` directo).
- **Descripción:** los módulos que usan `get_json` no invocan `assert_public_url` ni revalidan redirects. `follow_redirects=True` permite saltos fuera de política.
- **Impacto:** SSRF potencial hacia servicios internos o metadata cloud cuando una fuente devuelve un redirect controlado.
- **Severidad:** HIGH (confirmado por lectura; reproducción en `tests/test_security_gateway.py`).
- **Solución:** Network Security Gateway único, transporte con IP fijada, redirects manuales revalidados.
- **Estado:** remediado en Fase 1.

### AUD-02 — Ausencia de ciclo de vida de fuentes
- **Ubicación:** `GET /api/adapters`; `app/modules/base.py`.
- **Descripción:** el catálogo expone metadatos pero no persiste ejecuciones, tasas de error, última verificación ni estados reales (`AVAILABLE`, `DEGRADED`, …).
- **Impacto:** un adaptador puede figurar como operativo solo por existir su clase Python.
- **Severidad:** MEDIUM.
- **Estado:** remediado en Fase 3 (`app/source_registry.py`).

### AUD-03 — Evidencia sin sello criptográfico de conjunto
- **Ubicación:** `app/evidence.py`.
- **Descripción:** hay SHA-256 por registro, pero no manifiestos canónicos, checkpoints encadenados ni firmas verificables. El README no debe presentar el hash como prueba de autenticidad.
- **Impacto:** no se puede demostrar que un conjunto de evidencias no fue alterado en bloque.
- **Severidad:** HIGH (integridad).
- **Estado:** remediado en Fase 2 (`app/custody.py`).

### AUD-04 — Resolución de entidades basada en heurísticas no trazables
- **Ubicación:** `app/correlation.py`, `app/analysis.py`.
- **Descripción:** existen similitudes y comunidades, pero no candidatos persistentes con features, contradicciones, homónimos ni revisión humana.
- **Impacto:** riesgo de confirmar identidades por coincidencia débil.
- **Severidad:** HIGH (riesgo analítico y de privacidad).
- **Estado:** remediado en Fase 4 (`app/entity_resolution.py`).

### AUD-05 — Sin modelo temporal de vigencia
- **Ubicación:** `app/timeline.py`, tabla `edges`.
- **Descripción:** las aristas no guardan `valid_from`, `valid_until`, `first_seen`, `last_seen`. No hay replay.
- **Impacto:** conclusiones sobre relaciones extinguidas tratadas como actuales.
- **Severidad:** MEDIUM.
- **Estado:** remediado en Fase 5 (`app/temporal_intel.py`).

### AUD-06 — Sin capa CTI interoperable
- **Ubicación:** ausencia de tablas/endpoints.
- **Descripción:** no hay STIX 2.1, IOC lifecycle, TLP ni MITRE ATT&CK.
- **Severidad:** MEDIUM.
- **Estado:** remediado en Fase 7 (`app/cti.py`).

### AUD-07 — Parsers de documentos en proceso principal
- **Ubicación:** `app/modules/documents.py`.
- **Descripción:** la extracción OOXML/PDF ocurre en el proceso FastAPI; hay límites de tamaño y ZIP, pero no aislamiento por subproceso ni límites de CPU/RAM.
- **Impacto:** un documento malicioso puede degradar el servicio.
- **Severidad:** MEDIUM.
- **Estado:** mitigado en Fase 10 (`app/doc_guard.py`), con fallback seguro si no hay sandbox.

### AUD-08 — IA sin presupuestos ni registro de decisiones por agente
- **Ubicación:** `app/ai.py`.
- **Descripción:** hay neutralización de prompt injection y validación de esquema, pero no presupuesto de tokens/tiempo por agente ni `ai_agent_events`.
- **Severidad:** MEDIUM.
- **Estado:** remediado en Fase 9 (`app/agents.py`, `app/rag.py`).

### AUD-09 — Sin gobernanza de datos por caso
- **Ubicación:** ausencia de tablas/endpoints.
- **Descripción:** no hay finalidad, base de legitimación, retención, minimización ni borrado verificable.
- **Severidad:** HIGH (privacidad).
- **Estado:** remediado en Fase 12 (`app/privacy.py`).

### AUD-10 — Sin laboratorio de evaluación
- **Descripción:** no hay ground truth sintético ni métricas P/R/F1/Brier/ECE.
- **Severidad:** MEDIUM.
- **Estado:** remediado en Fase 13 (`app/evaluation.py`).

### AUD-11 — Cobertura de pruebas insuficiente para motores nuevos
- **Descripción:** no existen tests para gateway de red, cadena de custodia avanzada, CTI, resolución de entidades, grafo temporal, gobernanza ni evaluación.
- **Estado:** remediado con `tests/test_*.py` nuevos.

### AUD-12 — Documentación desalineada con la versión objetivo
- **Descripción:** README y CHANGELOG declaran 2.0.0; `.factory/SPEC.md` no cubre los 18 motores.
- **Estado:** actualizado en Fase 15.

## 3. Riesgos potenciales (no confirmados como vulnerabilidad)

| ID | Riesgo | Estado |
| :--- | :--- | :--- |
| RISK-01 | Fuentes que devuelven HTML con instrucciones embebidas para la IA | Mitigado con cuarentena de contenido; se mantiene como riesgo residual |
| RISK-02 | Dependencia de disponibilidad de APIs de terceros | Documentado; estados `UNAVAILABLE`/`RATE_LIMITED` |
| RISK-03 | Falsos positivos por acumulación de relaciones débiles | Mitigado con topes y decaimiento de confianza |
| RISK-04 | Geolocalización IP interpretada como ubicación física | Mitigado con niveles de precisión y advertencias |

## 4. Conclusión

El baseline es funcional y ya incorpora controles valiosos (WAL, jobs persistentes, validación de subidas, CSRF, Host validation, neutralización de prompt injection). Las brechas críticas son: **gobierno único de red**, **integridad de conjuntos de evidencia**, **resolución de entidades trazable**, **gobernanza de privacidad** y **ausencia de evaluación científica**. Todas se abordan en el roadmap 3.0.
