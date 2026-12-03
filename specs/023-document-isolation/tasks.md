# 023 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Worker
- [x] Límites
- [x] Validaciones
- [x] Persistencia
- [x] Tests

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_doc_guard.py
```

## Bloqueos y notas
OCR: NOT_CONFIGURED si Tesseract no está disponible; nunca se inventa texto.
