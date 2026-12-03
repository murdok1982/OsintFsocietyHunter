# 025 — Requirements

## Requisitos funcionales
- **1.** FR-025-01 Declarar finalidad, base, alcance y sensibilidad.
- **2.** FR-025-02 Definir retención válida.
- **3.** FR-025-03 Redactar PII con recuento.
- **4.** FR-025-04 Minimizar exportaciones.
- **5.** FR-025-05 Borrar con confirmación y verificación.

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
