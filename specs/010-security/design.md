# Security Hardening & Responsible Use — Design

## Enfoque

`security.py` centraliza `assert_public_url`, `safe_get`, `validate_upload`, `sanitize_text`, `RateLimiter`. Middleware añade cabeceras y request ID. Módulos que aceptan URLs usan `ctx.safe_get`.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
