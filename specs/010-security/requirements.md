# Security Hardening & Responsible Use — Requirements

## Funcionales

- REQ-090: SSRF con resolución y revalidación de redirects.
- REQ-091: Bloqueo de IPv4/IPv6 privadas, loopback, link-local y metadata.
- REQ-092: Validación de archivos/magic bytes/ZIP bomb.
- REQ-093: CSP, anti-clickjacking, nosniff, referrer policy.
- REQ-094: CSRF, rate limit, errores sin stack traces.
- REQ-095: Política de uso responsable.

## No funcionales

- Rendimiento y memoria dentro de presupuesto.
- Errores controlados y trazables con `request_id`.
- Compatibilidad Windows/Linux/macOS y modo offline cuando aplique.
- Sin secretos en logs ni respuestas.
- Cobertura de pruebas para caminos felices y fallos.
