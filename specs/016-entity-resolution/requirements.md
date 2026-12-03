# 016 — Requirements

## Requisitos funcionales
- **1.** FR-016-01 Normalizar Unicode y variantes de alias.
- **2.** FR-016-02 Puntuar pares con features explicables.
- **3.** FR-016-03 Marcar homónimos sin identificador fuerte.
- **4.** FR-016-04 Persistir candidatos y revisión humana.
- **5.** FR-016-05 No confirmar identidad automáticamente.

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
