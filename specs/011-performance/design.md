# Database & Performance Budgets — Design

## Enfoque

Índices por caso/tipo/estado. Batch writes. FTS triggers. Backup `VACUUM INTO`. Correlación con poda de candidatos y límites. Jobs async y SSE.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
