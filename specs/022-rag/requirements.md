# 022 — Requirements

## Requisitos funcionales
- **1.** FR-022-01 Chunking con solape y límites.
- **2.** FR-022-02 Búsqueda híbrida.
- **3.** FR-022-03 Citas con evidence_id y fuente.
- **4.** FR-022-04 Validar citas del caso.
- **5.** FR-022-05 Declarar embeddings no configurados.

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
