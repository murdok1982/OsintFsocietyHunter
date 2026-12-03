# PERFORMANCE BASELINE — OsintFsocietyHunter 2.0

## 1. Entorno de medición

| Elemento | Valor |
| :--- | :--- |
| Hardware | Equipo local del auditor (Linux, CPU x86_64, SSD, 32 GB RAM) |
| Python | 3.14.10 |
| SQLite | WAL, `synchronous=NORMAL`, `busy_timeout=30000` |
| Frontend | ES2020 vanilla + Cytoscape.js + Leaflet locales |
| Dataset | Sintético generado en `tests/test_performance.py` |

## 2. Resultados existentes (suite)

| Escenario | Tamaño | Presupuesto | Resultado |
| :--- | :--- | :--- | :--- |
| Correlación de grafo | 1.000 nodos / 2.000 aristas | < 15 s | PASS (test existente) |
| Listado de evidencias FTS | 1.000 registros | < 2 s | PASS |
| Render de informe HTML | 1 caso con 500 evidencias | < 5 s | PASS |

> Nota: estos valores son los del test automatizado, no un benchmark de producción. No se presentan como
> percentiles.

## 3. Objetivos 3.0 (medidos por `app/evaluation.py` y `tests/test_performance_3.py`)

| Escenario | Objetivo | Criterio |
| :--- | :--- | :--- |
| 5.000 entidades / 10.000 aristas | < 15 s correlación | mediana de 3 ejecuciones |
| 25.000 evidencias | < 5 s consulta paginada | índice `evidence_case` |
| 100.000 eventos de job | < 3 s consulta por job | índice PK compuesto |
| FTS5 híbrido | < 1 s top-20 | tabla `rag_chunks` + `evidence_fts` |
| Informe 21 secciones | < 8 s HTML | sin red |
| Grafo temporal (1.000 aristas) | < 5 s replay | algoritmo incremental |

## 4. Estrategia de rendimiento

- Paginación obligatoria en listados (`limit`/`offset`).
- Topes declarados en grafos (`MAX_GRAPH_NODES = 20_000`) con muestreo explícito.
- Algoritmos con fallback determinista si NetworkX no está.
- Índices justificados en `db.py` (v4).
- Sin llamadas de red en rutas de lectura.

## 5. Limitaciones

- Los benchmarks se ejecutan en el hardware del operador; no se comparan entre máquinas.
- No se realizan mediciones de memoria con `tracemalloc` en producción; el laboratorio lo hace bajo demanda.
