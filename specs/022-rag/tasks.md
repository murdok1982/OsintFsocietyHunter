# 022 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Chunking
- [x] Índice
- [x] Búsqueda híbrida
- [x] Citas
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_rag.py
```

## Bloqueos y notas
Embeddings semánticos: NOT_CONFIGURED; no se simula recuperación semántica.
