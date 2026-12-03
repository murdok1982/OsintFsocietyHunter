# 027 — Requirements

## Requisitos funcionales
- **1.** FR-027-01 Añadir workbenches 3.0.
- **2.** FR-027-02 Consumir solo APIs reales.
- **3.** FR-027-03 Implementar loading/empty/error.
- **4.** FR-027-04 Navegación por teclado y aria-current.
- **5.** FR-027-05 Responsive 375/768/1440.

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
