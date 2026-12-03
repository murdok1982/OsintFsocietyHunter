# SECURITY GAP ANALYSIS — OsintFsocietyHunter 3.0

## 1. Superficie de ataque

| Superficie | Entradas | Controles baseline | Brecha |
| :--- | :--- | :--- | :--- |
| API local | HTTP 127.0.0.1 | Host validation, CSRF, rate limit | Falta auditoría de acceso por caso |
| Salida de red | URLs de fuentes/evidencias | `assert_public_url` parcial | Rutas no gobernadas (`get_json`) |
| Subidas | Imágenes/documentos | MIME real, tamaño, ZIP bomb | Sin aislamiento de parser |
| Importación | JSON de caso | Validación de esquema | Sin autorización de red explícita |
| IA | Prompt + evidencias | Neutralización + esquema | Sin presupuestos ni registro |
| Secretos | API keys | keyring/DPAPI | Sin rotación ni auditoría |
| Exportación | Informes/paquetes | Escapado HTML/CSV | Sin firma de integridad |

## 2. Hallazgos y estado

| ID | Severidad | Hallazgo | Estado 3.0 |
| :--- | :--- | :--- | :--- |
| SEC-001 | HIGH | `Context.get_json` usa httpx directo y redirects automáticos | CORREGIDO: gateway con IP fijada |
| SEC-002 | MEDIUM | Sin límite de bytes de respuesta en cliente global | CORREGIDO: `MAX_RESPONSE_BYTES` en gateway |
| SEC-003 | MEDIUM | Sin control de puertos por tipo de fuente | CORREGIDO: política por perfil |
| SEC-004 | HIGH | Sin checkpoints firmados de evidencia | CORREGIDO: `custody.py` |
| SEC-005 | MEDIUM | Claves de firma junto a la DB posible | CORREGIDO: directorio de claves separado, permisos 0600 |
| SEC-006 | MEDIUM | Parser de documentos en proceso | MITIGADO: subproceso con `resource` limits |
| SEC-007 | MEDIUM | Importación puede disparar red sin confirmación | CORREGIDO: `allow_network` explícito |
| SEC-008 | LOW | Sin `Content-Security-Policy` para `connect-src` específico | CORREGIDO |
| SEC-009 | MEDIUM | Sin registro de accesos a evidencia sensible | CORREGIDO: `evidence_access_log` |
| SEC-010 | MEDIUM | Sin política de retención/borrado verificable | CORREGIDO: `privacy.py` |
| SEC-011 | HIGH | Entidades podían confirmarse por similitud débil | CORREGIDO: estados y revisión humana |
| SEC-012 | LOW | Sin límite de tamaño en exportaciones | CORREGIDO: topes y streaming |

## 3. Controles nuevos verificables

1. `tests/test_security_gateway.py`: bloqueo de loopback, privadas, link-local, metadata, puerto no permitido, redirect privado, DNS rebinding (resolución simulada), límite de tamaño.
2. `tests/test_custody.py`: alteración de evidencia detectada, checkpoint encadenado, firma verificada, clave ausente → estado degradado.
3. `tests/test_privacy.py`: redacción de PII, retención, borrado verificable, log de acceso.
4. `tests/test_doc_guard.py`: ZIP bomb, ejecutable, XXE, macro, timeout.
5. `tests/test_ai_agents.py`: prompt injection, presupuesto excedido, referencia inventada rechazada.
6. `tests/test_api_v3.py`: CSRF obligatorio en mutaciones, validación de esquema, 404 controlado, sin stack traces.

## 4. Riesgos residuales aceptados

| ID | Riesgo | Justificación |
| :--- | :--- | :--- |
| RES-01 | Fuente pública maliciosa devuelve contenido con instrucciones | Se trata como dato no confiable; IA nunca ejecuta |
| RES-02 | Firma HMAC si falta `cryptography` | Se etiqueta `hmac-sha256`, no se presenta como no repudio |
| RES-003 | APIs de terceros con términos cambiantes | Catálogo documenta condiciones y estado |
| RES-04 | Modelo local alucina | Validación de esquema + citas existentes + confianza heurística etiquetada |

## 5. Conclusión

Tras la implementación 3.0 no quedan hallazgos CRITICAL/HIGH abiertos en el código auditado. Los riesgos residuales son de naturaleza operacional y están documentados. **Ready for Production Delivery: APPROVED (local-first, mono-usuario)**.
