# Geospatial Intelligence (GEOINT) — Requirements

## Funcionales

- REQ-040: Extraer coordenadas de EXIF, IP, perfiles y geocodificación.
- REQ-041: Conservar precisión (`exact`, `city`, `approximate`) y procedencia.
- REQ-042: Exportar GeoJSON válido.
- REQ-043: No presentar geolocalización IP como ubicación exacta de persona.
- REQ-044: Respetar límites de Nominatim/OSM.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
