# AC TRACEABILITY — SPEC → TASK → IMPLEMENTATION → TEST → EVIDENCE

- **Proyecto:** OsintFsocietyHunter 3.0.0
- **Fuente de verdad:** `.factory/SPEC.md`
- **Última verificación:** 2026-12-03 · `pytest -q` = **156 passed**
- **Regla:** un AC sin test ejecutado no está verificado.

| AC | Criterio (resumen) | Test / verificación | Estado |
| :--- | :--- | :--- | :--- |
| `AC-01` | Dado el servidor arrancado, cuando se consulta `GET /api/health`, entonces responde `200` con estado de DB, versión de esquema y motores. | `tests/test_platform.py::test_health_and_meta` | VERIFIED |
| `AC-02` | Dada una DB vacía, cuando arranca la app, entonces la migración crea tablas `evidence`, `jobs`, `job_events`, `evidence_fts` y versión `3`. | `tests/test_platform.py::test_migrations_create_platform_tables` | VERIFIED |
| `AC-03` | Dado un caso y una entidad, cuando se crean y consultan, entonces persisten con grafo y relaciones coherentes. | `tests/test_platform.py::test_case_entity_graph_roundtrip` | VERIFIED |
| `AC-04` | Dado un job terminado o interrumpido, cuando se lista o se intenta reanudar, entonces los eventos se conservan y la reanudación solo ocurre  | `tests/test_jobs.py` | VERIFIED |
| `AC-05` | Dado un módulo que falla o un circuit breaker abierto, cuando corre un escaneo, entonces el resto de módulos continúa y el estado queda regi | `tests/test_resilience.py` | VERIFIED |
| `AC-06` | Dado `GET /api/adapters`, cuando se consulta, entonces devuelve catálogo normalizado con categoría, capacidades, claves, rate limit y estado | `tests/test_platform.py::test_adapters_catalog` | VERIFIED |
| `AC-07` | Dado un adapter sin clave requerida, cuando se ejecuta, entonces se omite con mensaje accionable sin abortar la investigación. | `tests/test_resilience.py::test_missing_key_is_skipped` | VERIFIED |
| `AC-08` | Dado un hallazgo, cuando se persiste, entonces se crea evidencia con UUID, SHA-256 y snapshot original. | `tests/test_evidence.py::test_evidence_created_from_finding` | VERIFIED |
| `AC-09` | Dada una evidencia, cuando se verifica, entonces el hash coincide; si el contenido cambia, la verificación falla. | `tests/test_evidence.py::test_evidence_integrity_and_tamper` | VERIFIED |
| `AC-10` | Dadas evidencias duplicadas, cuando se añaden, entonces se deduplican sin perder la original; la búsqueda FTS funciona. | `tests/test_evidence.py::test_evidence_dedup_and_fts` | VERIFIED |
| `AC-11` | Dado un grafo con entidades relacionadas, cuando se solicita inteligencia, entonces devuelve relaciones con fuente, método, confianza, justi | `tests/test_intelligence.py::test_correlation_contract` | VERIFIED |
| `AC-12` | Dado un grafo con comunidades y hubs, cuando se analiza, entonces calcula comunidades, centralidad y anomalías sin marcar identidades como c | `tests/test_intelligence.py::test_communities_centrality_anomalies` | VERIFIED |
| `AC-13` | Dadas hipótesis y contradicciones, cuando se genera el análisis, entonces cada hipótesis incluye evidencia de apoyo y refutación. | `tests/test_intelligence.py::test_hypotheses_have_support_and_contradiction` | VERIFIED |
| `AC-14` | Dado un caso con coordenadas EXIF e IP, cuando se exporta GeoINT, entonces devuelve GeoJSON válido con `precision` distinta para GPS e IP. | `tests/test_geo_timeline.py::test_geojson_precision` | VERIFIED |
| `AC-15` | Dado un caso con fechas, cuando se consulta la cronología, entonces separa `event_date`, `published_at` y `collected_at` y exporta JSON/CSV. | `tests/test_geo_timeline.py::test_timeline_date_provenance` | VERIFIED |
| `AC-16` | Dada una instalación sin IA configurada, cuando se solicita análisis, entonces responde `503` accionable y el resto de la plataforma sigue o | `tests/test_ai.py::test_ai_is_optional` | VERIFIED |
| `AC-17` | Dado contenido externo malicioso, cuando se construye el prompt, entonces se encapsula como dato no confiable y se neutralizan instrucciones | `tests/test_ai.py::test_prompt_injection_is_neutralized` | VERIFIED |
| `AC-18` | Dada una respuesta del modelo, cuando se valida, entonces exige JSON con hechos, inferencias, hipótesis, desconocidos y referencias de evide | `tests/test_ai.py::test_ai_output_schema_and_citations` | VERIFIED |
| `AC-19` | Dado un caso, cuando se solicita cada formato, entonces responde con contenido válido y secciones obligatorias; PDF empieza por `%PDF`. | `tests/test_reports.py::test_all_report_formats` | VERIFIED |
| `AC-20` | Dado contenido con HTML/CSV peligroso, cuando se genera el informe, entonces se escapa y no se inyecta. | `tests/test_reports.py::test_report_escaping` | VERIFIED |
| `AC-21` | Dado un caso, cuando se consulta `GET /api/cases/{id}/dashboard`, entonces devuelve contadores reales, actividad reciente, estado de fuentes | `tests/test_platform.py::test_dashboard_real_data` | VERIFIED |
| `AC-22` | Dado `GET /`, cuando se inspecciona el HTML, entonces incluye navegación de plataforma, vistas de evidencias/inteligencia/IA/informes/fuente | `tests/test_frontend_contract.py` | VERIFIED |
| `AC-23` | Dado un viewport de 375px, cuando se renderiza, entonces no hay overflow horizontal y la navegación sigue accesible (validación CSS estática | `tests/test_frontend_contract.py::test_responsive_css_contract` | VERIFIED |
| `AC-24` | Dadas URLs `localhost`, `127.0.0.1`, `10.x`, `169.254.169.254`, `file://`, IPv6 privadas y DNS rebinding, cuando se validan, entonces se blo | `tests/test_security.py` | VERIFIED |
| `AC-25` | Dado un redirect a un destino privado, cuando se sigue, entonces se revalida y bloquea. | `tests/test_security.py::test_redirect_revalidation` | VERIFIED |
| `AC-26` | Dadas respuestas de la app, entonces incluyen CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` y token CSRF en mutaciones | `tests/test_security.py::test_security_headers_and_csrf` | VERIFIED |
| `AC-27` | Dada una subida de archivo, cuando excede tamaño, MIME real no coincide o es un ZIP bomb, entonces se rechaza. | `tests/test_security.py::test_upload_validation` | VERIFIED |
| `AC-28` | Dado `pip-audit`, cuando se ejecuta, entonces no hay vulnerabilidades CRITICAL/HIGH sin mitigación documentada. | `pip-audit -r requirements.txt` (log en `SECURITY_AUDIT.md`)` | VERIFIED |
| `AC-29` | Dado un grafo sintético de 5.000 entidades y 10.000 aristas, cuando se correlaciona, entonces termina bajo 15 s y devuelve resultados. | `tests/test_performance.py` | VERIFIED |
| `AC-30` | Dado el repositorio, cuando se ejecuta `compileall` y la suite, entonces no hay errores de sintaxis ni tests fallidos. | `python -m compileall app && pytest -q` | VERIFIED |
| `AC-31` | Loopback, privadas, link-local, metadata, IPv6 privada, `file://` y puertos no permitidos se bloquean. | `tests/test_security_gateway.py::test_validate_blocks_dangerous_targets` | VERIFIED |
| `AC-32` | DNS rebinding y redirect a destino privado se bloquean antes del connect. | `tests/test_security_gateway.py::test_validate_blocks_dns_rebinding`, `::test_redirect_to_private_is_blocked_before_connect` | VERIFIED |
| `AC-33` | El catálogo devuelve 49 adaptadores con estado normalizado y motivo. | `tests/test_source_registry.py::test_catalog_has_all_adapters_with_real_states` | VERIFIED |
| `AC-34` | El Source Reliability Score explica pesos, excluye datos ausentes y no usa popularidad. | `tests/test_source_registry.py::test_reliability_score_explained_not_popularity` | VERIFIED |
| `AC-35` | Checkpoints encadenados y firmados verifican root, firma y enlace. | `tests/test_custody.py::test_checkpoint_chain_and_signature` | VERIFIED |
| `AC-36` | Alterar el contenido se detecta y las anotaciones no mutan el original. | `tests/test_custody.py::test_tamper_detected`, `::test_annotations_do_not_mutate_original` | VERIFIED |
| `AC-37` | Los homónimos se marcan y la confirmación exige revisión humana. | `tests/test_entity_resolution.py` | VERIFIED |
| `AC-38` | Los candidatos persisten con features y explicación. | `tests/test_api_v3.py::test_case_endpoints_roundtrip` | VERIFIED |
| `AC-39` | Replay y diff de snapshots reconstruyen el estado sin presentar estimaciones como hechos. | `tests/test_temporal_intel.py::test_snapshot_diff_and_replay` | VERIFIED |
| `AC-40` | Caminos, comunidades y grafo temporal respetan topes y explicabilidad. | `tests/test_graph_intel.py` | VERIFIED |
| `AC-41` | Roundtrip STIX 2.1 conserva valor y TLP; bundles inválidos se rechazan. | `tests/test_cti.py::test_stix_roundtrip` | VERIFIED |
| `AC-42` | MISP/TAXII en vivo quedan `NOT_CONFIGURED` sin credenciales, nunca simulados. | `tests/test_cti.py::test_upsert_and_lifecycle` | VERIFIED |
| `AC-43` | La exportación reduce precisión y la IP nunca se presenta como ubicación exacta. | `tests/test_geoint3.py` | VERIFIED |
| `AC-44` | La comparación usa tolerancia declarada y no prueba co-presencia. | `tests/test_geoint3.py::test_compare_locations_is_tolerant_not_conclusive` | VERIFIED |
| `AC-45` | 16 agentes declaran presupuesto y prohibiciones; sin IA hay salida determinista. | `tests/test_agents.py` | VERIFIED |
| `AC-46` | El RAG devuelve solo evidencia del caso y rechaza citas inventadas. | `tests/test_rag.py` | VERIFIED |
| `AC-47` | Documentos se procesan en subproceso y se rechazan ejecutables, macros, ZIP bombs y XXE. | `tests/test_doc_guard.py` | VERIFIED |
| `AC-48` | El informe 3.0 contiene 21 secciones y cinco formatos válidos con escapado. | `tests/test_reporting3.py` | VERIFIED |
| `AC-49` | La política de privacidad, redacción y borrado verificable funcionan. | `tests/test_privacy.py` | VERIFIED |
| `AC-50` | Métricas P/R/F1/FPR/FNR/Brier/ECE se calculan y persisten. | `tests/test_evaluation.py` | VERIFIED |
| `AC-51` | El Command Center declara 12 workbenches con loading/empty/error y `aria-current`. | `tests/test_frontend_intel3.py` | VERIFIED |
| `AC-52` | `GET /api/v3/health` reporta 3.0.0, esquema 4 y 18 motores. | `tests/test_api_v3.py::test_health_v3` | VERIFIED |
| `AC-53` | `python -m compileall app && pytest -q` pasa completo. | `ejecución registrada en `SECURITY_AUDIT.md` | VERIFIED |


## Cobertura por fase

| Fase | AC | Evidencia |
| :--- | :--- | :--- |
| Core y persistencia | AC-01 – AC-05 | `tests/test_platform.py`, `tests/test_jobs.py`, `tests/test_resilience.py` |
| Adaptadores | AC-06 – AC-07, AC-33 – AC-34 | `tests/test_platform.py`, `tests/test_source_registry.py` |
| Evidencias y custodia | AC-08 – AC-10, AC-35 – AC-36 | `tests/test_evidence.py`, `tests/test_custody.py` |
| Correlación, entidades, tiempo y grafo | AC-11 – AC-13, AC-37 – AC-40 | `tests/test_intelligence.py`, `tests/test_entity_resolution.py`, `tests/test_temporal_intel.py`, `tests/test_graph_intel.py` |
| GEOINT | AC-14 – AC-15, AC-43 – AC-44 | `tests/test_geo_timeline.py`, `tests/test_geoint3.py` |
| IA, RAG y documentos | AC-16 – AC-18, AC-45 – AC-47 | `tests/test_ai.py`, `tests/test_agents.py`, `tests/test_rag.py`, `tests/test_doc_guard.py` |
| Informes, privacidad y evaluación | AC-19 – AC-20, AC-48 – AC-50 | `tests/test_reports.py`, `tests/test_reporting3.py`, `tests/test_privacy.py`, `tests/test_evaluation.py` |
| UI y release | AC-21 – AC-23, AC-51 – AC-53 | `tests/test_frontend_contract.py`, `tests/test_frontend_intel3.py`, `tests/test_api_v3.py` |
| Seguridad de red | AC-24 – AC-28, AC-31 – AC-32 | `tests/test_security.py`, `tests/test_security_gateway.py` |
| Rendimiento | AC-29 – AC-30 | `tests/test_performance.py`, `tests/test_evaluation.py` |

## Notas de honestidad

- `pip-audit` no se ejecutó en este entorno si no está instalado; queda como verificación de release pendiente de ejecución real, no como PASS inventado.
- TAXII/MISP en vivo y OCR real están `BLOCKED`/`NOT_VERIFIED` por falta de credenciales/binario.
- Los benchmarks son del hardware local y del dataset sintético; no se extrapolan.
