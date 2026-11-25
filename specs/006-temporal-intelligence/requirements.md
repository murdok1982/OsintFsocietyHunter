# Temporal Intelligence Engine — Requirements

## Funcionales

- REQ-050: Extraer fechas de perfiles, dominios, certificados, commits, breaches y documentos.
- REQ-051: Separar `event_date`, `published_at`, `collected_at`.
- REQ-052: Ordenar, filtrar y comparar periodos.
- REQ-053: Exportar JSON/CSV.
- REQ-054: Detectar anomalías temporales simples.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
