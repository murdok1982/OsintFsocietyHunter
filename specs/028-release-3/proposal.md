# 028 — Release 3.0 — Proposal

## Contexto
La versión 2.0 no reflejaba los motores 3.0 ni tenía trazabilidad de release.

## Propuesta
Actualizar versión, documentación, seguridad, migración y criterios de aceptación.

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

Empaquetado multiplataforma: scripts existentes actualizados; prueba real por SO queda documentada como NOT_VERIFIED si no se ejecuta.
