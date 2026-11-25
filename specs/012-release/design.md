# Packaging, Documentation & Release — Design

## Enfoque

`osintfsocietyhunter.spec` + scripts `build_linux.sh`, `build_macos.sh`, `build_exe.bat`. `tools/diagnostics.py` reporta entorno sin secretos. Documentos raíz y `docs/`. Release checklist en PROJECT_STATUS.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
