# 019 — Cyber Threat Intelligence — Proposal

## Contexto
No existía interoperabilidad STIX/TAXII/MISP ni ciclo de vida de IOC.

## Propuesta
Normalizar IOCs, exportar/importar STIX 2.1 y preparar payload MISP sin conexión obligatoria.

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

Conector TAXII/MISP en vivo: NOT_VERIFIED hasta disponer de endpoint y credenciales.
