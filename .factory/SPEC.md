# PROJECT SPECIFICATION (SINGLE SOURCE OF TRUTH)

- **Project Name:** OsintFsocietyHunter — Advanced Intelligence Platform
- **Version:** 3.0.0
- **Status:** `VERIFIED (3.0.0)`
- **Target Stack:** Python 3.11+ · FastAPI · SQLite (WAL, FTS5) · httpx/AsyncIO · vanilla ES2020 frontend · Cytoscape.js · Leaflet · NetworkX (correlation)
- **Last Updated By:** `@architect`
- **Repository baseline:** `letox4/OsintHunter` v1.1 (FastAPI + SQLite + vanilla JS desktop OSINT app, 49 modules)

---

## 1. SCOPE & BOUNDARIES

### 1.1 In-Scope (Entregables Obligatorios)
- Estabilización del núcleo: jobs persistentes, reanudación, cancelación, backoff+jitter, circuit breakers, caché, deduplicación, métricas.
- Contrato uniforme de adaptadores OSINT y catálogo de fuentes con estado operativo real.
- Motor de evidencias inmutable, versionado, hash SHA-256, verificación de integridad y exportación.
- Motor de correlación explicable: resolución de entidades, similitud, comunidades, centralidad, anomalías, hipótesis y contradicciones.
- GEOINT: capas GeoJSON con precisión y procedencia; nunca presentar geolocalización IP como ubicación exacta de una persona.
- Inteligencia temporal: separación explícita entre fecha del evento, publicación y recopilación.
- IA local opcional multi-agente (Ollama/OpenAI-compatible), RAG sobre evidencias, defensa ante prompt injection y salida estructurada hechos/inferencias/hipótesis/desconocidos.
- Informes profesionales en HTML, Markdown, JSON, CSV y PDF sin dependencias comerciales.
- Rediseño visual completo dark cyber-intelligence con navegación de plataforma y estados loading/empty/error.
- Endurecimiento AppSec: SSRF, validación de archivos, cabeceras, CSRF, límites, secretos.
- Documentación de instalación, arquitectura, seguridad, uso, fuentes y despliegue multiplataforma.

### 1.2 Out-of-Scope (Exclusiones Explícitas)
- APIs comerciales de pago obligatorias o suscripciones.
- Automatizar elusión de CAPTCHA, autenticación, controles de acceso o restricciones de plataformas.
- Acceso a cuentas ajenas, prueba de credenciales, vigilancia clandestina o acciones externas autónomas.
- Servicios cloud obligatorios (PostgreSQL/Redis) para una app de escritorio local.
- Ejecución de documentos recopilados o de contenido activo.
- Sustituir funcionalidad real por datos ficticios o pantallas simuladas.

---

## 2. USER ROLES & ACCESS MATRIX

Aplicación local mono-usuario con perímetro de confianza en `127.0.0.1`; no hay multiusuario ni RBAC remoto.

| Role | Description | Auth Required | Allowed Resources / Actions |
| :--- | :--- | :--- | :--- |
| `local-analyst` | Usuario del escritorio | Sesión local + CSRF token | CRUD de casos, evidencias, jobs, informes, IA local, ajustes |
| `external-content` | Página/documento recopilado | Nunca | Solo lectura como dato no confiable; jamás instrucciones ni acciones |
| `local-process` | Proceso FastAPI/uvicorn | Loopback + Host validado | Acceso a SQLite y red de salida sujeta a política SSRF |

---

## 3. FUNCTIONAL REQUIREMENTS & ACCEPTANCE CRITERIA

> **Regla para `@qa-verifier`:** Ningún `AC-XX` puede marcarse `[x]` sin un test automatizado o comando de verificación ejecutado con éxito.

### Feature 1: Core, persistencia y jobs
- **REQ-01:** El motor debe persistir jobs y eventos en SQLite, sobrevivir reinicios, permitir cancelación y reanudación segura.
  - [x] **AC-01:** Dado el servidor arrancado, cuando se consulta `GET /api/health`, entonces responde `200` con estado de DB, versión de esquema y motores.
    - *Verification Test:* `tests/test_platform.py::test_health_and_meta`
  - [x] **AC-02:** Dada una DB vacía, cuando arranca la app, entonces la migración crea tablas `evidence`, `jobs`, `job_events`, `evidence_fts` y versión de esquema `>= 3` (actual `4`).
    - *Verification Test:* `tests/test_platform.py::test_migrations_create_platform_tables`
  - [x] **AC-03:** Dado un caso y una entidad, cuando se crean y consultan, entonces persisten con grafo y relaciones coherentes.
    - *Verification Test:* `tests/test_platform.py::test_case_entity_graph_roundtrip`
  - [x] **AC-04:** Dado un job terminado o interrumpido, cuando se lista o se intenta reanudar, entonces los eventos se conservan y la reanudación solo ocurre si el payload es válido.
    - *Verification Test:* `tests/test_jobs.py`
  - [x] **AC-05:** Dado un módulo que falla o un circuit breaker abierto, cuando corre un escaneo, entonces el resto de módulos continúa y el estado queda registrado.
    - *Verification Test:* `tests/test_resilience.py`

### Feature 2: Adaptadores y fuentes
- **REQ-02:** Todo adaptador expone identificador, nombre, categoría, configuración, capacidades, estado, ejecución, resultado normalizado, errores y límites.
  - [x] **AC-06:** Dado `GET /api/adapters`, cuando se consulta, entonces devuelve catálogo normalizado con categoría, capacidades, claves, rate limit y estado de circuit breaker.
    - *Verification Test:* `tests/test_platform.py::test_adapters_catalog`
  - [x] **AC-07:** Dado un adapter sin clave requerida, cuando se ejecuta, entonces se omite con mensaje accionable sin abortar la investigación.
    - *Verification Test:* `tests/test_resilience.py::test_missing_key_is_skipped`

### Feature 3: Evidencias
- **REQ-03:** Cada evidencia conserva original, hash, procedencia, método, fechas, transformaciones, verificación y confianza; nunca se sobrescribe silenciosamente.
  - [x] **AC-08:** Dado un hallazgo, cuando se persiste, entonces se crea evidencia con UUID, SHA-256 y snapshot original.
    - *Verification Test:* `tests/test_evidence.py::test_evidence_created_from_finding`
  - [x] **AC-09:** Dada una evidencia, cuando se verifica, entonces el hash coincide; si el contenido cambia, la verificación falla.
    - *Verification Test:* `tests/test_evidence.py::test_evidence_integrity_and_tamper`
  - [x] **AC-10:** Dadas evidencias duplicadas, cuando se añaden, entonces se deduplican sin perder la original; la búsqueda FTS funciona.
    - *Verification Test:* `tests/test_evidence.py::test_evidence_dedup_and_fts`

### Feature 4: Correlación
- **REQ-04:** La correlación debe ser multidimensional y explicable, sin convertir coincidencias en identidades confirmadas.
  - [x] **AC-11:** Dado un grafo con entidades relacionadas, cuando se solicita inteligencia, entonces devuelve relaciones con fuente, método, confianza, justificación y estado de verificación.
    - *Verification Test:* `tests/test_intelligence.py::test_correlation_contract`
  - [x] **AC-12:** Dado un grafo con comunidades y hubs, cuando se analiza, entonces calcula comunidades, centralidad y anomalías sin marcar identidades como confirmadas.
    - *Verification Test:* `tests/test_intelligence.py::test_communities_centrality_anomalies`
  - [x] **AC-13:** Dadas hipótesis y contradicciones, cuando se genera el análisis, entonces cada hipótesis incluye evidencia de apoyo y refutación.
    - *Verification Test:* `tests/test_intelligence.py::test_hypotheses_have_support_and_contradiction`

### Feature 5: GEOINT y temporal
- **REQ-05:** Localizaciones y eventos deben conservar precisión, procedencia y tipo de fecha.
  - [x] **AC-14:** Dado un caso con coordenadas EXIF e IP, cuando se exporta GeoINT, entonces devuelve GeoJSON válido con `precision` distinta para GPS e IP.
    - *Verification Test:* `tests/test_geo_timeline.py::test_geojson_precision`
  - [x] **AC-15:** Dado un caso con fechas, cuando se consulta la cronología, entonces separa `event_date`, `published_at` y `collected_at` y exporta JSON/CSV.
    - *Verification Test:* `tests/test_geo_timeline.py::test_timeline_date_provenance`

### Feature 6: IA local
- **REQ-06:** La IA es opcional, multi-agente, basada en evidencias y resistente a prompt injection.
  - [x] **AC-16:** Dada una instalación sin IA configurada, cuando se solicita análisis, entonces responde `503` accionable y el resto de la plataforma sigue operativo.
    - *Verification Test:* `tests/test_ai.py::test_ai_is_optional`
  - [x] **AC-17:** Dado contenido externo malicioso, cuando se construye el prompt, entonces se encapsula como dato no confiable y se neutralizan instrucciones.
    - *Verification Test:* `tests/test_ai.py::test_prompt_injection_is_neutralized`
  - [x] **AC-18:** Dada una respuesta del modelo, cuando se valida, entonces exige JSON con hechos, inferencias, hipótesis, desconocidos y referencias de evidencia existentes.
    - *Verification Test:* `tests/test_ai.py::test_ai_output_schema_and_citations`

### Feature 7: Informes
- **REQ-07:** Generar informes profesionales en PDF, HTML, JSON, CSV y Markdown con secciones obligatorias.
  - [x] **AC-19:** Dado un caso, cuando se solicita cada formato, entonces responde con contenido válido y secciones obligatorias; PDF empieza por `%PDF`.
    - *Verification Test:* `tests/test_reports.py::test_all_report_formats`
  - [x] **AC-20:** Dado contenido con HTML/CSV peligroso, cuando se genera el informe, entonces se escapa y no se inyecta.
    - *Verification Test:* `tests/test_reports.py::test_report_escaping`

### Feature 8: Dashboard y UI
- **REQ-08:** Dashboard y navegación deben usar datos reales y cubrir loading/empty/error, responsive y accesibilidad.
  - [x] **AC-21:** Dado un caso, cuando se consulta `GET /api/cases/{id}/dashboard`, entonces devuelve contadores reales, actividad reciente, estado de fuentes y recursos.
    - *Verification Test:* `tests/test_platform.py::test_dashboard_real_data`
  - [x] **AC-22:** Dado `GET /`, cuando se inspecciona el HTML, entonces incluye navegación de plataforma, vistas de evidencias/inteligencia/IA/informes/fuentes y tokens de diseño.
    - *Verification Test:* `tests/test_frontend_contract.py`
  - [x] **AC-23:** Dado un viewport de 375px, cuando se renderiza, entonces no hay overflow horizontal y la navegación sigue accesible (validación CSS estática + revisión de código).
    - *Verification Test:* `tests/test_frontend_contract.py::test_responsive_css_contract`

### Feature 9: Seguridad
- **REQ-09:** Toda salida HTTP a URLs no confiables debe aplicar política SSRF estricta, con revalidación tras redirecciones.
  - [x] **AC-24:** Dadas URLs `localhost`, `127.0.0.1`, `10.x`, `169.254.169.254`, `file://`, IPv6 privadas y DNS rebinding, cuando se validan, entonces se bloquean.
    - *Verification Test:* `tests/test_security.py`
  - [x] **AC-25:** Dado un redirect a un destino privado, cuando se sigue, entonces se revalida y bloquea.
    - *Verification Test:* `tests/test_security.py::test_redirect_revalidation`
  - [x] **AC-26:** Dadas respuestas de la app, entonces incluyen CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` y token CSRF en mutaciones.
    - *Verification Test:* `tests/test_security.py::test_security_headers_and_csrf`
  - [x] **AC-27:** Dada una subida de archivo, cuando excede tamaño, MIME real no coincide o es un ZIP bomb, entonces se rechaza.
    - *Verification Test:* `tests/test_security.py::test_upload_validation`
  - [x] **AC-28:** Dado `pip-audit`, cuando se ejecuta, entonces no hay vulnerabilidades CRITICAL/HIGH sin mitigación documentada.
    - *Verification Test:* `pip-audit -r requirements.txt` (log en `SECURITY_AUDIT.md`)

### Feature 10: Rendimiento y calidad
- **REQ-10:** La UI no se bloquea y el backend mantiene presupuestos de tiempo/memoria con grafos grandes.
  - [x] **AC-29:** Dado un grafo sintético de 5.000 entidades y 10.000 aristas, cuando se correlaciona, entonces termina bajo 15 s y devuelve resultados.
    - *Verification Test:* `tests/test_performance.py`
  - [x] **AC-30:** Dado el repositorio, cuando se ejecuta `compileall` y la suite, entonces no hay errores de sintaxis ni tests fallidos.
    - *Verification Test:* `python -m compileall app && pytest -q`

---

## 4. UI/UX & AESTHETIC CONTRACT (`@ui-artisan` Gate)

- **Visual Direction:** Consola de ciberinteligencia profesional, dark, alta legibilidad, densidad controlada, sin neón excesivo.
- **Design Tokens (CSS Variables):**
  - Background Canvas / Surface / Secondary: `#080D16` / `#101927` / `#172437`
  - Border / Border strong: `#25374B` / `#35506B`
  - Text Primary / Secondary / Muted: `#EAF1FA` / `#9AAAC0` / `#6E8199`
  - Accent Primary / Secondary: `#FF8A00` / `#00A8FF`
  - Semantic Success / Warning / Danger: `#20C997` / `#FFC857` / `#FF5263`
  - Typography: `"Inter", "Segoe UI", system-ui` / display `"Bahnschrift", "Inter"` / mono `"JetBrains Mono", "Cascadia Code", monospace`
  - Spacing scale: múltiplos de 4px; radius `6/10/14px`; sombras sutiles.
- **Mandatory UI States (100% de vistas con datos):**
  - [x] **Loading State:** skeletons estructurales con contexto.
  - [x] **Empty State:** mensaje claro + CTA primario.
  - [x] **Error State:** banner recuperable con reintento y detalle no sensible.
- **Responsiveness & Accessibility:**
  - [x] Layout funcional sin scroll horizontal en `375px`, `768px`, `1440px`.
  - [x] Contraste WCAG AA y `focus-visible` en navegación/controles.
  - [x] `aria-current`, roles y labels en navegación y paneles.

---

## 5. EDGE CASES & ERROR HANDLING MATRIX

| Scenario | Trigger | Expected System Behavior | HTTP Status |
| :--- | :--- | :--- | :--- |
| Caso inexistente | ID inválido o borrado | `404` con mensaje controlado | `404` |
| Entidad duplicada | Mismo tipo/valor normalizado | Upsert idempotente, sin duplicar evidencia idéntica | `200` |
| Fuente caída | Timeout / 5xx / WAF | Job continúa; run `error`; circuit breaker acumula fallos | `200` (job) |
| Sin clave API | Módulo opcional | `skipped` accionable; resto continúa | `200` (job) |
| SSRF | URL privada/metadata/rebinding | Bloqueo previo y tras redirect | `400` |
| Archivo enorme | Upload > límite | Rechazo temprano | `413` |
| ZIP bomb | Ratio/entradas excesivo | Rechazo sin descomprimir | `400` |
| IA no configurada | Sin base/modelo | `503` accionable; plataforma operativa | `503` |
| Prompt injection | Texto externo con instrucciones | Se trata como dato; no se ejecuta | `200` |
| PDF no disponible | Fallo del generador | `500` controlado con request ID, sin stack trace | `500` |
| DB bloqueada | Escritura concurrente | WAL + reintento acotado | `503` |
| Job interrumpido | Reinicio del proceso | Marcado `interrupted`; reanudable si payload válido | `409/200` |

---

## 6. 3.0 — ADVANCED INTELLIGENCE ENGINES (SPEC 013–028)

> Cada motor se especifica en `specs/0XX-*` con proposal, requirements, design, acceptance-criteria,
> tasks y test-plan. Los criterios siguientes tienen verificación ejecutable.

### Feature 11: Network Security Gateway
- **REQ-11:** Toda salida HTTP pasa por una única política con IP fijada y redirects revalidados.
  - [x] **AC-31:** Loopback, privadas, link-local, metadata, IPv6 privada, `file://` y puertos no permitidos se bloquean.
    - *Verification Test:* `tests/test_security_gateway.py::test_validate_blocks_dangerous_targets`
  - [x] **AC-32:** DNS rebinding y redirect a destino privado se bloquean antes del connect.
    - *Verification Test:* `tests/test_security_gateway.py::test_validate_blocks_dns_rebinding`, `::test_redirect_to_private_is_blocked_before_connect`

### Feature 12: Source Intelligence
- **REQ-12:** El estado del adaptador se deriva de ejecuciones y configuración, no de su existencia.
  - [x] **AC-33:** El catálogo devuelve 49 adaptadores con estado normalizado y motivo.
    - *Verification Test:* `tests/test_source_registry.py::test_catalog_has_all_adapters_with_real_states`
  - [x] **AC-34:** El Source Reliability Score explica pesos, excluye datos ausentes y no usa popularidad.
    - *Verification Test:* `tests/test_source_registry.py::test_reliability_score_explained_not_popularity`

### Feature 13: Evidence Custody
- **REQ-13:** La integridad del conjunto es verificable y la evidencia original es inmutable.
  - [x] **AC-35:** Checkpoints encadenados y firmados verifican root, firma y enlace.
    - *Verification Test:* `tests/test_custody.py::test_checkpoint_chain_and_signature`
  - [x] **AC-36:** Alterar el contenido se detecta y las anotaciones no mutan el original.
    - *Verification Test:* `tests/test_custody.py::test_tamper_detected`, `::test_annotations_do_not_mutate_original`

### Feature 14: Entity Resolution
- **REQ-14:** Ninguna identidad se confirma por alias, foto o infraestructura.
  - [x] **AC-37:** Los homónimos se marcan y la confirmación exige revisión humana.
    - *Verification Test:* `tests/test_entity_resolution.py`
  - [x] **AC-38:** Los candidatos persisten con features y explicación.
    - *Verification Test:* `tests/test_api_v3.py::test_case_endpoints_roundtrip`

### Feature 15: Temporal & Graph Intelligence
- **REQ-15:** Las relaciones tienen vigencia y el grafo advierte de relaciones débiles.
  - [x] **AC-39:** Replay y diff de snapshots reconstruyen el estado sin presentar estimaciones como hechos.
    - *Verification Test:* `tests/test_temporal_intel.py::test_snapshot_diff_and_replay`
  - [x] **AC-40:** Caminos, comunidades y grafo temporal respetan topes y explicabilidad.
    - *Verification Test:* `tests/test_graph_intel.py`

### Feature 16: CTI
- **REQ-16:** IOCs interoperables con STIX 2.1, TLP y ciclo de vida.
  - [x] **AC-41:** Roundtrip STIX 2.1 conserva valor y TLP; bundles inválidos se rechazan.
    - *Verification Test:* `tests/test_cti.py::test_stix_roundtrip`
  - [x] **AC-42:** MISP/TAXII en vivo quedan `NOT_CONFIGURED` sin credenciales, nunca simulados.
    - *Verification Test:* `tests/test_cti.py::test_upsert_and_lifecycle`

### Feature 17: GEOINT
- **REQ-17:** Cada punto declara precisión y admite reducción/seudonimización.
  - [x] **AC-43:** La exportación reduce precisión y la IP nunca se presenta como ubicación exacta.
    - *Verification Test:* `tests/test_geoint3.py`
  - [x] **AC-44:** La comparación usa tolerancia declarada y no prueba co-presencia.
    - *Verification Test:* `tests/test_geoint3.py::test_compare_locations_is_tolerant_not_conclusive`

### Feature 18: Local AI, RAG & Documents
- **REQ-18:** IA opcional, con presupuestos, citas verificables y contenido externo como dato.
  - [x] **AC-45:** 16 agentes declaran presupuesto y prohibiciones; sin IA hay salida determinista.
    - *Verification Test:* `tests/test_agents.py`
  - [x] **AC-46:** El RAG devuelve solo evidencia del caso y rechaza citas inventadas.
    - *Verification Test:* `tests/test_rag.py`
  - [x] **AC-47:** Documentos se procesan en subproceso y se rechazan ejecutables, macros, ZIP bombs y XXE.
    - *Verification Test:* `tests/test_doc_guard.py`

### Feature 19: Reporting, Privacy & Evaluation
- **REQ-19:** Informe de 21 secciones, gobernanza de datos y evaluación reproducible.
  - [x] **AC-48:** El informe 3.0 contiene 21 secciones y cinco formatos válidos con escapado.
    - *Verification Test:* `tests/test_reporting3.py`
  - [x] **AC-49:** La política de privacidad, redacción y borrado verificable funcionan.
    - *Verification Test:* `tests/test_privacy.py`
  - [x] **AC-50:** Métricas P/R/F1/FPR/FNR/Brier/ECE se calculan y persisten.
    - *Verification Test:* `tests/test_evaluation.py`

### Feature 20: Command Center UI
- **REQ-20:** Workbenches 3.0 con datos reales, estados y accesibilidad.
  - [x] **AC-51:** El Command Center declara 12 workbenches con loading/empty/error y `aria-current`.
    - *Verification Test:* `tests/test_frontend_intel3.py`

### Feature 21: Release 3.0
- **REQ-21:** Versión, migración y suite verificadas.
  - [x] **AC-52:** `GET /api/v3/health` reporta 3.0.0, esquema 4 y 18 motores.
    - *Verification Test:* `tests/test_api_v3.py::test_health_v3`
  - [x] **AC-53:** `python -m compileall app && pytest -q` pasa completo.
    - *Verification Test:* ejecución registrada en `SECURITY_AUDIT.md`
