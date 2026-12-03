# 014 — Evidence Custody 3.0 — Proposal

## Contexto
El hash por registro no permitía demostrar integridad de un conjunto ni detectar cambios posteriores.

## Propuesta
Añadir manifiestos canónicos, checkpoints encadenados, firmas locales y anotaciones append-only.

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

Limitación explícita: HMAC no aporta no-repudio; SHA-256 no prueba veracidad de la fuente.
