# Local Multi-Agent AI Intelligence — Requirements

## Funcionales

- REQ-060: Ollama/OpenAI-compatible opcional; sin configurar no bloquea nada.
- REQ-061: Agentes Director, Identity, Infrastructure, SOCMINT, GEOINT, Document, Temporal, Verification y Report Writer.
- REQ-062: RAG con referencias a evidencias internas.
- REQ-063: Distinguir hechos, inferencias, hipótesis y desconocidos.
- REQ-064: No inventar fuentes; validar citas.
- REQ-065: Contenido externo = dato no confiable.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
