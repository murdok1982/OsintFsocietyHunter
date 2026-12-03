# 020 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Niveles de precisión
- [x] Reducción
- [x] Comparación
- [x] Seudonimización
- [x] Resumen sensible
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_geoint3.py
```

## Bloqueos y notas
La geolocalización IP es aproximada y nunca equivale a la posición de una persona.
