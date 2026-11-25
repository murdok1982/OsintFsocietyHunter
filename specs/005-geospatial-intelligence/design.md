# Geospatial Intelligence (GEOINT) — Design

## Enfoque

`geoint.py` recorre entidades `location`, `ip`, `image` y atributos `_lat/_lon`, construye `FeatureCollection` con propiedades `precision`, `source`, `entity_id`, `collected_at`. El frontend pinta capas por precisión. Exportación vía endpoint.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
