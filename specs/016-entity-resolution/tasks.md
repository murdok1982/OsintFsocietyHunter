# 016 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Normalización
- [x] Variantes de alias
- [x] Features y scoring
- [x] Persistencia de candidatos
- [x] Revisión humana
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_entity_resolution.py
```

## Bloqueos y notas
Confirmar un candidato crea una arista manual `posible_misma_entidad`; no fusiona entidades.
