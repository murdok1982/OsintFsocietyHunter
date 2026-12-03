# 019 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Normalización IOC
- [x] Tabla CTI
- [x] STIX export/import
- [x] MITRE
- [x] MISP payload
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_cti.py
```

## Bloqueos y notas
Conector TAXII/MISP en vivo: NOT_VERIFIED hasta disponer de endpoint y credenciales.
