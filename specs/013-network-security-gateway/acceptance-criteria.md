# 013 — Acceptance Criteria

> Ningún criterio se marca verificado sin ejecutar su test.

- [x] **AC-013-01:** URLs loopback, privadas, link-local, metadata, IPv6 privada, `file://`, credenciales embebidas y puertos no permitidos se bloquean.
  - *Verificación:* `tests/test_security_gateway.py::test_validate_blocks_dangerous_targets`
- [x] **AC-013-02:** DNS rebinding (resolución a IP privada) se bloquea antes del connect.
  - *Verificación:* `tests/test_security_gateway.py::test_validate_blocks_dns_rebinding`
- [x] **AC-013-03:** La conexión usa la IP aprobada y el SNI del host.
  - *Verificación:* `tests/test_security_gateway.py::test_fetch_uses_approved_ip_and_caps_body`
- [x] **AC-013-04:** Un redirect a destino privado no llega a abrir conexión.
  - *Verificación:* `tests/test_security_gateway.py::test_redirect_to_private_is_blocked_before_connect`
- [x] **AC-013-05:** El transporte httpx bloquea loopback y permite destinos públicos simulados.
  - *Verificación:* `tests/test_security_gateway.py::test_httpx_transport_is_governed`

## Criterio de bloqueo
Si un test falla, la tarea vuelve a `[~]` con `Retries: n/3`. A los 3 fallos se marca `[!]` y se
replantea el diseño con `@architect`.
