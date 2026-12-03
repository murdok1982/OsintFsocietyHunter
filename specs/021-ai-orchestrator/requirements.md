# 021 — Requirements

## Requisitos funcionales
- **1.** FR-021-01 Definir 16 agentes con presupuesto.
- **2.** FR-021-02 Registrar runs y eventos.
- **3.** FR-021-03 Neutralizar prompt injection.
- **4.** FR-021-04 Validar salida y citas existentes.
- **5.** FR-021-05 Funcionar sin IA con salida determinista.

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
