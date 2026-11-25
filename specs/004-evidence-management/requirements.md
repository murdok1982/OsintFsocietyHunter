# Evidence Intelligence & Chain of Custody — Requirements

## Funcionales

- REQ-030: UUID, caso, entidad, fuente, URL, fechas, método, SHA-256, contenido, transformaciones, verificación, confianza, notas.
- REQ-031: Integridad y detección de manipulación.
- REQ-032: Deduplicación determinista y versionado.
- REQ-033: Exportación/importación y registro de operaciones.
- REQ-034: Separar original, normalizado e inferencia.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
