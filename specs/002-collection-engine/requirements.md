# OSINT Collection Engine & Adapter Contract — Requirements

## Funcionales

- REQ-010: Contrato con id, nombre, categoría, configuración, capacidades, estado, ejecución, resultado normalizado, errores y límites.
- REQ-011: Catálogo `/api/adapters` con estado de breaker y claves.
- REQ-012: Fallo/omitido de una fuente no detiene la investigación.
- REQ-013: Normalización y deduplicación de hallazgos.
- REQ-014: Cobertura de username, email, dominio, IP, documentos, threat intel y fuentes públicas.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
