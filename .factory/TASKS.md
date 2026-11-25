# AUTONOMOUS EXECUTION BACKLOG

- **Project Name:** OsintFsocietyHunter — Advanced Intelligence Platform
- **Version:** 2.0.0
- **Current Phase:** `COMPLETED`
- **Progress:** `30 / 30` tasks verified (`100%`)
- **State Legend:**
  - `- [x]` Pending (Listo para ejecutar)
  - `- [~]` In Progress (Asignado a subagente activo)
  - `- [x]` Verified Done (`@qa-verifier` aprobó build + tests + AC)
  - `- [!]` Blocked (Alcanzó 3/3 reintentos — requiere intervención de `@architect`)

---

## PHASE 0: AUDITORÍA, ESPECIFICACIONES & BASELINE

- [x] **TASK-001:** Auditar el 100% del repositorio y documentar arquitectura, brechas y riesgos.
  - **Owner:** `@architect`
  - **Depends On:** `NONE`
  - **Spec Ref:** `SPEC.md §1`, `ARCHITECTURE.md §2`
  - **Target Files:** `.factory/*`, `PROJECT_STATUS.md`, `specs/**`
  - **Verification:** revisión de árbol completo + `python -m compileall app`
  - **Retries:** `0/3`

- [x] **TASK-002:** Crear especificaciones 001–012 con proposal, requirements, design, tasks, acceptance-criteria y test-plan.
  - **Owner:** `@architect`
  - **Depends On:** `TASK-001`
  - **Spec Ref:** `SPEC.md`
  - **Target Files:** `specs/001-*` … `specs/012-*`, `PROJECT_STATUS.md`
  - **Verification:** `find specs -type f | wc -l` >= 72
  - **Retries:** `0/3`

---

## PHASE 1: CORE STABILIZATION

- [x] **TASK-003:** Migración DB v3: evidencias, jobs, job_events, FTS5, índices, foreign keys y backups.
  - **Owner:** `@builder` -> `@qa-verifier`
  - **Depends On:** `TASK-001`
  - **Spec Ref:** `AC-02`, `ARCHITECTURE.md §3`
  - **Target Files:** `app/db.py`
  - **Verification:** `pytest tests/test_platform.py::test_migrations_create_platform_tables`
  - **Retries:** `0/3`

- [x] **TASK-004:** Métricas, health, logging estructurado y recursos.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-003`
  - **Spec Ref:** `AC-01`, `AC-21`
  - **Target Files:** `app/metrics.py`, `app/main.py`
  - **Verification:** `pytest tests/test_platform.py::test_health_and_meta`
  - **Retries:** `0/3`

- [x] **TASK-005:** Caché TTL single-flight y deduplicación.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-003`
  - **Spec Ref:** `REQ-01`
  - **Target Files:** `app/cache.py`
  - **Verification:** `pytest tests/test_resilience.py`
  - **Retries:** `0/3`

- [x] **TASK-006:** Backoff exponencial con jitter, timeouts y circuit breakers integrados en el motor.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-005`
  - **Spec Ref:** `AC-05`
  - **Target Files:** `app/resilience.py`, `app/engine.py`
  - **Verification:** `pytest tests/test_resilience.py`
  - **Retries:** `0/3`

- [x] **TASK-007:** Jobs persistentes, replay de eventos, cancelación y reanudación tras reinicio.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-003`
  - **Spec Ref:** `AC-04`
  - **Target Files:** `app/engine.py`, `app/db.py`, `app/main.py`
  - **Verification:** `pytest tests/test_jobs.py`
  - **Retries:** `0/3`

- [x] **TASK-008:** Contrato de adaptador enriquecido y endpoint `/api/adapters`.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-006`
  - **Spec Ref:** `AC-06`, `AC-07`
  - **Target Files:** `app/modules/base.py`, `app/main.py`
  - **Verification:** `pytest tests/test_platform.py::test_adapters_catalog`
  - **Retries:** `0/3`

---

## PHASE 2: INTELIGENCIA & EVIDENCIAS

- [x] **TASK-009:** Modelo y servicio de evidencias inmutables, dedup, versionado, verificación y exportación.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-003`
  - **Spec Ref:** `AC-08`, `AC-09`, `AC-10`
  - **Target Files:** `app/evidence.py`, `app/db.py`, `app/main.py`
  - **Verification:** `pytest tests/test_evidence.py`
  - **Retries:** `0/3`

- [x] **TASK-010:** Captura automática de evidencias desde hallazgos del motor sin duplicar ni sobrescribir.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-009`
  - **Spec Ref:** `AC-08`
  - **Target Files:** `app/engine.py`, `app/evidence.py`
  - **Verification:** `pytest tests/test_evidence.py::test_evidence_created_from_finding`
  - **Retries:** `0/3`

- [x] **TASK-011:** Motor de correlación: resolución, similitud, relaciones explicables, comunidades, centralidad y anomalías.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-009`
  - **Spec Ref:** `AC-11`, `AC-12`
  - **Target Files:** `app/correlation.py`, `app/main.py`
  - **Verification:** `pytest tests/test_intelligence.py`
  - **Retries:** `0/3`

- [x] **TASK-012:** Hipótesis, contradicciones y estados de verificación sin confirmación automática.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-011`
  - **Spec Ref:** `AC-13`
  - **Target Files:** `app/correlation.py`
  - **Verification:** `pytest tests/test_intelligence.py::test_hypotheses_have_support_and_contradiction`
  - **Retries:** `0/3`

- [x] **TASK-013:** GEOINT: extracción de coordenadas, precisión, procedencia y GeoJSON.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-011`
  - **Spec Ref:** `AC-14`
  - **Target Files:** `app/geoint.py`, `app/main.py`
  - **Verification:** `pytest tests/test_geo_timeline.py::test_geojson_precision`
  - **Retries:** `0/3`

- [x] **TASK-014:** Inteligencia temporal con separación evento/publicación/recopilación y exportación.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-011`
  - **Spec Ref:** `AC-15`
  - **Target Files:** `app/timeline.py`, `app/main.py`
  - **Verification:** `pytest tests/test_geo_timeline.py::test_timeline_date_provenance`
  - **Retries:** `0/3`

---

## PHASE 3: IA, INFORMES & UI

- [x] **TASK-015:** Orquestador IA local multi-agente, RAG y estado opcional.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-009`
  - **Spec Ref:** `AC-16`, `AC-18`
  - **Target Files:** `app/ai.py`, `app/main.py`
  - **Verification:** `pytest tests/test_ai.py`
  - **Retries:** `0/3`

- [x] **TASK-016:** Defensa frente a prompt injection y validación estricta de citas.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-015`
  - **Spec Ref:** `AC-17`, `AC-18`
  - **Target Files:** `app/ai.py`
  - **Verification:** `pytest tests/test_ai.py::test_prompt_injection_is_neutralized`
  - **Retries:** `0/3`

- [x] **TASK-017:** Generador de informes JSON/MD/HTML/CSV/PDF con secciones obligatorias y escapado.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-011`, `TASK-013`, `TASK-014`
  - **Spec Ref:** `AC-19`, `AC-20`
  - **Target Files:** `app/reports.py`, `app/main.py`
  - **Verification:** `pytest tests/test_reports.py`
  - **Retries:** `0/3`

- [x] **TASK-018:** Rediseño visual: tokens, rail de navegación, dashboard real y vistas de plataforma.
  - **Owner:** `@builder` -> `@ui-artisan`
  - **Depends On:** `TASK-017`
  - **Spec Ref:** `AC-21`, `AC-22`, `SPEC.md §4`
  - **Target Files:** `web/index.html`, `web/style.css`, `web/platform.css`, `web/platform.js`
  - **Verification:** `pytest tests/test_frontend_contract.py`
  - **Retries:** `0/3`

- [x] **TASK-019:** Evidence Workbench, Intelligence/Correlation, AI Console, Reports y Source Manager en UI.
  - **Owner:** `@builder` -> `@ui-artisan`
  - **Depends On:** `TASK-018`
  - **Spec Ref:** `AC-22`
  - **Target Files:** `web/platform.js`, `web/platform.css`
  - **Verification:** `pytest tests/test_frontend_contract.py`
  - **Retries:** `0/3`

- [x] **TASK-020:** Responsive 375/768/1440, accesibilidad, focus-visible y estados loading/empty/error.
  - **Owner:** `@ui-artisan`
  - **Depends On:** `TASK-019`
  - **Spec Ref:** `AC-23`, `SPEC.md §4`
  - **Target Files:** `web/style.css`, `web/platform.css`, `web/platform.js`
  - **Verification:** `pytest tests/test_frontend_contract.py::test_responsive_css_contract`
  - **Retries:** `0/3`

---

## PHASE 4: SECURITY, PERFORMANCE & RELEASE

- [x] **TASK-021:** SSRF estricto con resolución DNS, bloqueo de rangos y revalidación de redirects.
  - **Owner:** `@builder` -> `@redteam-auditor`
  - **Depends On:** `TASK-008`
  - **Spec Ref:** `AC-24`, `AC-25`
  - **Target Files:** `app/security.py`, `app/web` modules, `app/main.py`
  - **Verification:** `pytest tests/test_security.py`
  - **Retries:** `0/3`

- [x] **TASK-022:** Validación de uploads, magic bytes, ZIP bomb, límites y sanitización.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-021`
  - **Spec Ref:** `AC-27`
  - **Target Files:** `app/security.py`, `app/main.py`
  - **Verification:** `pytest tests/test_security.py::test_upload_validation`
  - **Retries:** `0/3`

- [x] **TASK-023:** Cabeceras CSP/anti-clickjacking, request IDs, rate limit y errores sin stack traces.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-021`
  - **Spec Ref:** `AC-26`
  - **Target Files:** `app/main.py`
  - **Verification:** `pytest tests/test_security.py::test_security_headers_and_csrf`
  - **Retries:** `0/3`

- [x] **TASK-024:** Optimización DB: índices, WAL, FTS, consultas y presupuesto de rendimiento 5k/10k.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-011`
  - **Spec Ref:** `AC-29`
  - **Target Files:** `app/db.py`, `app/correlation.py`
  - **Verification:** `pytest tests/test_performance.py`
  - **Retries:** `0/3`

- [x] **TASK-025:** Instaladores y scripts multiplataforma (Windows/Linux/macOS), icono, datos, diagnóstico.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-023`
  - **Spec Ref:** `SPEC.md §1`
  - **Target Files:** `scripts/build_*.sh`, `build_exe.bat`, `osintfsocietyhunter.spec`, `tools/diagnostics.py`
  - **Verification:** `bash -n scripts/build_linux.sh && python tools/diagnostics.py --help`
  - **Retries:** `0/3`

- [x] **TASK-026:** Documentación completa: README, INSTALLATION, ARCHITECTURE, SECURITY, CONTRIBUTING, TROUBLESHOOTING, USER_GUIDE, DEVELOPER_GUIDE, SOURCE_CATALOG, PRIVACY, CHANGELOG.
  - **Owner:** `@builder`
  - **Depends On:** `TASK-025`
  - **Spec Ref:** `SPEC.md §1`
  - **Target Files:** `*.md`, `docs/*.md`
  - **Verification:** `ls README.md INSTALLATION.md ARCHITECTURE.md SECURITY.md ...`
  - **Retries:** `0/3`

- [x] **TASK-027:** Suite de tests: plataforma, jobs, resiliencia, evidencias, inteligencia, geo/timeline, IA, informes, seguridad, performance, frontend.
  - **Owner:** `@qa-verifier`
  - **Depends On:** `TASK-017`, `TASK-023`
  - **Spec Ref:** `AC-01`–`AC-30`
  - **Target Files:** `tests/**`, `pytest.ini`
  - **Verification:** `pytest -q`
  - **Retries:** `0/3`

- [x] **TASK-028:** Auditoría adversarial AppSec y remediación de CRITICAL/HIGH.
  - **Owner:** `@redteam-auditor`
  - **Depends On:** `TASK-027`
  - **Spec Ref:** `SECURITY_AUDIT.md`
  - **Target Files:** `.factory/SECURITY_AUDIT.md`
  - **Verification:** `0 CRITICAL and 0 HIGH OPEN`
  - **Retries:** `0/3`

- [x] **TASK-029:** Ejecutar `pip-audit`, `compileall`, suite completa y validación de instalación limpia.
  - **Owner:** `@qa-verifier`
  - **Depends On:** `TASK-028`
  - **Spec Ref:** `AC-28`, `AC-30`
  - **Target Files:** `.factory/SECURITY_AUDIT.md`, `PROJECT_STATUS.md`
  - **Verification:** `python -m compileall app && pytest -q && pip-audit -r requirements.txt`
  - **Retries:** `0/3`

- [x] **TASK-030:** Actualizar PROJECT_STATUS, CHANGELOG, criterios AC y commit final atómico.
  - **Owner:** `@architect`
  - **Depends On:** `TASK-029`
  - **Spec Ref:** `SPEC.md §3`
  - **Target Files:** `PROJECT_STATUS.md`, `CHANGELOG.md`, `.factory/*`
  - **Verification:** `grep -c '\- \[x\]' .factory/TASKS.md` == 30
  - **Retries:** `0/3`

---

## DYNAMIC SECURITY & QA REMEDIATION QUEUE

> `@redteam-auditor` o `@qa-verifier` añaden aquí tareas `SEC-FIX-XXX` si detectan fallos antes del Exit Gate.

*(Vacío inicialmente)*

---

## CIRCUIT BREAKER & FAILURE ESCALATION LOG

| Task ID | Attempt | Failure Symptom / Stack Trace Summary | Root Cause & Architectural Fix (`@architect`) |
| :--- | :--- | :--- | :--- |
| — | — | — | — |
