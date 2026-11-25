# Intelligence Correlation Engine — Design

## Enfoque

`correlation.py` construye un grafo desde SQLite. Usa NetworkX si está disponible y fallback propio (label propagation, PageRank). Genera relaciones candidatas por alias normalizado, tokens, infraestructura compartida y hashes. Cada relación incluye `confidence` calibrada y `explanation`. Las hipótesis se derivan de hubs/alias y listan `support`/`contradictions`.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
