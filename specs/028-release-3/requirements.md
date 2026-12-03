# 028 — Requirements

## Requisitos funcionales
- **1.** FR-028-01 Versionar 3.0.0.
- **2.** FR-028-02 Documentar instalación y límites.
- **3.** FR-028-03 Registrar auditoría de seguridad.
- **4.** FR-028-04 Verificar migración v3→v4.
- **5.** FR-028-05 Ejecutar suite completa.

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
