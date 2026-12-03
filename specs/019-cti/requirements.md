# 019 — Requirements

## Requisitos funcionales
- **1.** FR-019-01 Normalizar y validar IOCs.
- **2.** FR-019-02 Gestionar TLP y ciclo de vida.
- **3.** FR-019-03 Exportar/importar STIX 2.1.
- **4.** FR-019-04 Mapear MITRE ATT&CK por etiquetas.
- **5.** FR-019-05 Generar payload MISP y declarar NOT_CONFIGURED sin credenciales.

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
