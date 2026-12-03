# 027 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Workbenches
- [x] CSS
- [x] Navegación
- [x] Estados
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_frontend_intel3.py
pytest tests/test_frontend_contract.py
```

## Bloqueos y notas
Sin librerías externas nuevas; Cytoscape y Leaflet siguen siendo locales.
