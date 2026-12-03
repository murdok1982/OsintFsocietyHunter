# 014 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Manifiesto canónico
- [x] Checkpoints encadenados
- [x] Gestión de claves Ed25519/HMAC
- [x] Anotaciones append-only
- [x] Paquete de exportación
- [x] Tests de integridad

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_custody.py
pytest tests/test_evidence.py
```

## Bloqueos y notas
Limitación explícita: HMAC no aporta no-repudio; SHA-256 no prueba veracidad de la fuente.
