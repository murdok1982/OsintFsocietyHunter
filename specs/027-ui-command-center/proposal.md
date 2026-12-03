# 027 — UI Command Center 3.0 — Proposal

## Contexto
Faltaban workbenches para fiabilidad, entidades, CTI, custodia, hipótesis, agentes y evaluación.

## Propuesta
Añadir un Command Center con 12 workbenches, estados UX y navegación accesible.

## Alcance
- Motores y contratos descritos en `requirements.md`.
- Persistencia aditiva en SQLite (esquema v4).
- API bajo `/api/v3` cuando aplica.
- Pruebas automatizadas indicadas en `test-plan.md`.

## No objetivos
- Sustituir datos reales por simulaciones.
- Bypass de autenticación, CAPTCHA o controles de acceso.
- Dependencias cloud obligatorias.
- Afirmar identidades o autoría sin revisión humana.

## Riesgos
| Riesgo | Mitigación |
| :--- | :--- |
| Regresión de contratos existentes | Endpoints nuevos bajo `/api/v3`; suite completa |
| Falsos positivos analíticos | Etiquetas `candidate`/`hypothesis`, explicación y revisión humana |
| Coste de red | Gateway con límites y rate limit |
| Datos sensibles | Minimización y reducción de precisión |

Sin librerías externas nuevas; Cytoscape y Leaflet siguen siendo locales.
