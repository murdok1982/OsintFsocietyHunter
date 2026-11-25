# Core Stabilization & Persistent Jobs — Proposal

## Contexto

El motor actual mantiene jobs y eventos solo en memoria; un reinicio pierde el progreso y no existe reanudación. Se propone persistir jobs/eventos en SQLite, añadir estados explícitos, cancelación segura y reanudación validada, manteniendo el contrato SSE existente.

## Resultado esperado

Implementación verificable, sin placeholders, integrada en la arquitectura existente y cubierta por pruebas automatizadas.

## Fuera de alcance

APIs comerciales obligatorias, elusión de controles de acceso y datos ficticios en producción.
