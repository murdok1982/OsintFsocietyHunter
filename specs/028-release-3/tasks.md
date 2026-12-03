# 028 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Versionado
- [x] README/CHANGELOG
- [x] Auditoría
- [x] Migración
- [x] Suite final
- [x] Release notes

## Evidencia de verificación
```bash
python -m compileall app
python -m compileall app
pytest -q
pip-audit -r requirements.txt
```

## Bloqueos y notas
Empaquetado multiplataforma: scripts existentes actualizados; prueba real por SO queda documentada como NOT_VERIFIED si no se ejecuta.
