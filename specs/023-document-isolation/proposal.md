# 023 — Document Intelligence Isolation — Proposal

## Contexto
Los parsers se ejecutaban en el proceso principal sin límites de CPU/RAM.

## Propuesta
Worker aislado en subproceso con límites y rechazo de contenido activo.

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

OCR: NOT_CONFIGURED si Tesseract no está disponible; nunca se inventa texto.
