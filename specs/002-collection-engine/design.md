# OSINT Collection Engine & Adapter Contract — Design

## Enfoque

`Module` añade `category`, `capabilities`, `rate_limit`, `requires_network`, `license`. `meta()` devuelve contrato completo. El catálogo se construye desde `REGISTRY` y `metrics`/breakers. Los adaptadores existentes heredan defaults por tipo de input; se sobrescriben categorías clave.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
