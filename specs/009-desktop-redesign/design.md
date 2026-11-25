# Desktop Platform Redesign — Design

## Enfoque

Rail lateral + shell. `platform.js` gestiona navegación y vistas nuevas; `app.js` conserva grafo/mapa/timeline. `platform.css` define cards, tablas, badges, estados y responsive. Dashboard consume `/api/cases/{id}/dashboard`. Evidencias/IA/informes/fuentes consumen sus endpoints.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
