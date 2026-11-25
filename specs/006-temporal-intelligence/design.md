# Temporal Intelligence Engine — Design

## Enfoque

`timeline.py` mapea claves de atributos a tipos de fecha y parsea múltiples formatos ISO/RFC/fechas humanas. Devuelve eventos con `kind`, `date`, `provenance`, `entity_id`, `source`. El frontend agrupa por periodo y permite filtrar.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
