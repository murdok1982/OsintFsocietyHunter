# 020 — Requirements

## Requisitos funcionales
- **1.** FR-020-01 Clasificar precisión.
- **2.** FR-020-02 Reducir coordenadas por nivel.
- **3.** FR-020-03 Comparar con tolerancia declarada.
- **4.** FR-020-04 Seudonimizar sin perder trazabilidad interna.
- **5.** FR-020-05 Advertir sobre PII geográfica.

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
