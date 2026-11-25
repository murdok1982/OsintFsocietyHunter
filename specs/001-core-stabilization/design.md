# Core Stabilization & Persistent Jobs — Design

## Enfoque

Migración DB v3. `Job` emite a un `JobStore` transaccional. `Engine.start_*` guarda payload. Al arrancar, `recover_jobs()` marca `running` como `interrupted`. `/api/jobs/{id}/resume` reconstruye el scan solo si payload y entidad siguen existiendo. `resilience.py` implementa breaker por módulo y retry con jitter. `cache.py` implementa TTL + single-flight.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
