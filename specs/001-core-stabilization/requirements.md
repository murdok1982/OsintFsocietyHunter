# Core Stabilization & Persistent Jobs — Requirements

## Funcionales

- REQ-001: Persistir job (id, caso, tipo, payload, estado, timestamps) y cada evento.
- REQ-002: Sobrevivir reinicios marcando jobs `interrupted` y permitir reanudar scans válidos.
- REQ-003: Cancelación cooperativa que conserva hallazgos parciales.
- REQ-004: Backoff+jitter, timeouts, caché single-flight y circuit breakers por adaptador.
- REQ-005: Métricas y health con estado real de DB, motores y recursos.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
