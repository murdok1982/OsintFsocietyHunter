# 021 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Registro de 16 agentes
- [x] Runs y eventos
- [x] Anti-inyección
- [x] Validación
- [x] Modo determinista
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_agents.py
pytest tests/test_ai.py
```

## Bloqueos y notas
La confianza reportada por el modelo se etiqueta `model_reported_not_calibrated`.
