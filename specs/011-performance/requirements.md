# Database & Performance Budgets — Requirements

## Funcionales

- REQ-100: Migraciones e índices.
- REQ-101: WAL, transacciones, foreign keys.
- REQ-102: FTS5 para evidencias.
- REQ-103: Backups consistentes y retención.
- REQ-104: Correlación 5k/10k bajo 15 s.
- REQ-105: UI no bloqueante.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
