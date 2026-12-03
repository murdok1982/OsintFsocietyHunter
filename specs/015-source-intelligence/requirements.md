# 015 — Requirements

## Requisitos funcionales
- **1.** FR-015-01 Registrar cada ejecución con estado, ítems, error y tiempos.
- **2.** FR-015-02 Derivar estados AVAILABLE..NOT_CHECKED.
- **3.** FR-015-03 Calcular fiabilidad con pesos y explicación.
- **4.** FR-015-04 Detectar dependencia por dominio raíz.
- **5.** FR-015-05 Medir cobertura por caso.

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
