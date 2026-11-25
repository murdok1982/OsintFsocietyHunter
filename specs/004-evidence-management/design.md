# Evidence Intelligence & Chain of Custody — Design

## Enfoque

Tabla `evidence` con `dedup_key` único y `content` inmutable. `evidence.py` crea snapshots JSON canónicos, calcula SHA-256 y versiona. Triggers FTS5. La API expone listado, creación manual, verificación y exportación. El motor registra evidencia al crear/enriquecer entidades.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
