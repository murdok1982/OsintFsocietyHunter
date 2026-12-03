# 013 — Network Security Gateway — Proposal

## Contexto
Existían rutas httpx directas y redirects automáticos que eludían la política SSRF.

## Propuesta
Centralizar toda salida HTTP en un gateway con IP fijada, revalidación de redirects y límites.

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

Perfiles: `public` (80/443), `api` (80/443), `custom` (8080/8443). El User-Agent es identificable.
