# Professional Intelligence Reporting — Requirements

## Funcionales

- REQ-070: PDF, HTML, JSON, CSV y Markdown.
- REQ-071: Portada, resumen ejecutivo, objetivo, alcance, metodología, fuentes, evidencias, correlaciones, cronología, grafo, confianza, limitaciones, hipótesis, conclusiones y anexos.
- REQ-072: No presentar inferencias como hechos.
- REQ-073: Escapado HTML/CSV.
- REQ-074: Sin dependencias comerciales.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
