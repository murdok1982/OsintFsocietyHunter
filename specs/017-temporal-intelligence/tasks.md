# 017 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Modelo temporal
- [x] Contradicciones
- [x] Snapshots
- [x] Replay
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_temporal_intel.py
```

## Bloqueos y notas
El replay no prueba que un hecho existiera antes de su primera observación.
