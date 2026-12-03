# 013 — Tasks

- **Estado global:** VERIFIED
- **Retries:** 0/3
- **Dependencias:** fases previas del roadmap 3.0

## Backlog atómico
- [x] Gateway y política de puertos
- [x] Transporte con IP fijada
- [x] Límite de respuesta y cabeceras
- [x] Rate limit por host
- [x] Integración en engine.make_client
- [x] Tests de SSRF/rebinding/redirect

## Evidencia de verificación
```bash
python -m compileall app
pytest tests/test_security_gateway.py
pytest tests/test_security.py
```

## Bloqueos y notas
Perfiles: `public` (80/443), `api` (80/443), `custom` (8080/8443). El User-Agent es identificable.
