# 017 — Requirements

## Requisitos funcionales
- **1.** FR-017-01 Separar las seis categorías temporales.
- **2.** FR-017-02 Persistir relaciones con vigencia.
- **3.** FR-017-03 Detectar contradicciones temporales.
- **4.** FR-017-04 Capturar y comparar snapshots.
- **5.** FR-017-05 Reconstruir el estado en una fecha.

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
