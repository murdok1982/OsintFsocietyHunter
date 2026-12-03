# 015 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Tabla source_runs
- [x] Estados normalizados
- [x] Score explicable
- [x] Agrupación de independencia
- [x] Cobertura por caso
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_source_registry.py
```

## Bloqueos y notas
Integraciones sin clave quedan NOT_CONFIGURED; nunca se simulan resultados.
