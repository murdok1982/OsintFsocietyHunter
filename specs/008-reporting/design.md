# Professional Intelligence Reporting — Design

## Enfoque

`reports.py` construye un `ReportBundle` desde graph, correlation, geoint, timeline y evidence. Renderizadores por formato. PDF propio con Helvetica/Latin-1 y paginación. CSV con quoting estándar. HTML con CSS embebido e `html.escape`.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
