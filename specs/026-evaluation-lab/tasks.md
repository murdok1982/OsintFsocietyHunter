# 026 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Dataset sintético
- [x] Métricas
- [x] Calibración
- [x] Benchmark de grafo
- [x] Persistencia
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_evaluation.py
pytest tests/test_performance.py
```

## Bloqueos y notas
Precision/recall no se optimizan a costa de conclusiones; el dataset es sintético.
