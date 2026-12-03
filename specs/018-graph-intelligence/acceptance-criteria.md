# 018 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-018-01:** El análisis devuelve comunidades, centralidad y explicación por arista.
  - *Verificación:* `tests/test_graph_intel.py::test_analyze_returns_explainable_structure`
- [x] **AC-018-02:** Los caminos se calculan con profundidad límite.
  - *Verificación:* `tests/test_graph_intel.py::test_shortest_path`
- [x] **AC-018-03:** Infraestructura compartida no confirma identidad.
  - *Verificación:* `tests/test_graph_intel.py::test_shared_infrastructure_does_not_confirm_identity`
- [x] **AC-018-04:** El grafo temporal respeta la vigencia.
  - *Verificación:* `tests/test_graph_intel.py::test_temporal_graph_uses_validity`
- [x] **AC-018-05:** La puntuación agregada se etiqueta como heurística.
  - *Verificación:* `tests/test_graph_intel.py::test_aggregate_score_is_labelled_heuristic`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
