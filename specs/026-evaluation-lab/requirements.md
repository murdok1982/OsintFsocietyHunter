# 026 — Requirements

## Requisitos funcionales
- **1.** FR-026-01 Generar dataset sintético reproducible.
- **2.** FR-026-02 Calcular métricas binarias.
- **3.** FR-026-03 Calcular calibración ECE.
- **4.** FR-026-04 Medir rendimiento de grafo.
- **5.** FR-026-05 Persistir ejecuciones.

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
