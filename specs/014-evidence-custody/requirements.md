# 014 — Requirements

## Requisitos funcionales
- **1.** FR-014-01 Serializar manifiestos canónicos por caso.
- **2.** FR-014-02 Encadenar checkpoints con `prev_hash`.
- **3.** FR-014-03 Firmar checkpoints con clave fuera de la base de datos.
- **4.** FR-014-04 Separar anotaciones de la evidencia original.
- **5.** FR-014-05 Registrar accesos y exportar paquete reproducible.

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
