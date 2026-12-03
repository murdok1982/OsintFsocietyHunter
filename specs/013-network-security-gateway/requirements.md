# 013 — Requirements

## Requisitos funcionales
- **1.** FR-013-01 Validar esquema, host, puerto y todas las IPs resueltas.
- **2.** FR-013-02 Abrir la conexión TCP contra la IP aprobada y usar SNI del host original.
- **3.** FR-013-03 Revalidar cada redirect y limitar su número.
- **4.** FR-013-04 Imponer límites de bytes, cabeceras, timeout y rate limit por host.
- **5.** FR-013-05 Exponer un transporte httpx gobernado para los módulos existentes.

## Requisitos no funcionales
- **RNF-01:** Sin nuevas dependencias obligatorias de infraestructura.
- **RNF-02:** Errores controlados sin stack traces hacia el cliente.
- **RNF-03:** Toda operación sensible queda auditada.
- **RNF-04:** Documentación y pruebas actualizadas en el mismo cambio.
- **RNF-05:** La plataforma sigue operativa sin IA y sin APIs comerciales.

## Contratos externos
- Entradas validadas con Pydantic v2 o funciones explícitas.
- Salidas JSON serializables; fechas epoch en segundos.
- IDs de evidencia UUID; hashes SHA-256.

## Fuera de alcance
- Automatizar acciones ofensivas o vigilancia no autorizada.
- Presentar confianza heurística como probabilidad calibrada.
