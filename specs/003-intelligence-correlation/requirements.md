# Intelligence Correlation Engine — Requirements

## Funcionales

- REQ-020: Relaciones con evidencia, fuente, fecha, método, confianza, justificación y verificación.
- REQ-021: Resolución exacta y aproximada de entidades/alias.
- REQ-022: Comunidades, centralidad y anomalías.
- REQ-023: Hipótesis con evidencia de apoyo y contradicción.
- REQ-024: No auto-confirmar identidades; puntuación explicable.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
