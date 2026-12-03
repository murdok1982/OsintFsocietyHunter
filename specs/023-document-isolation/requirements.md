# 023 — Requirements

## Requisitos funcionales
- **1.** FR-023-01 Ejecutar el parser en subproceso.
- **2.** FR-023-02 Aplicar límites de CPU/RAM/tiempo.
- **3.** FR-023-03 Rechazar ejecutables, macros y contenido activo.
- **4.** FR-023-04 Bloquear ZIP bombs y XXE.
- **5.** FR-023-05 Extraer metadatos y texto sin ejecutar.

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
