# Local Multi-Agent AI Intelligence — Design

## Enfoque

`ai.py` define agentes con system prompts. `build_rag_context` selecciona evidencias por solapamiento BM25 simplificado. `neutralize_untrusted` delimita y neutraliza instrucciones. `validate_ai_output` exige JSON y citas existentes. Endpoints status/analyze. Errores 503 accionables.

## Contratos

- Entradas validadas en frontera (Pydantic/modelos).
- Salidas JSON estables y documentadas.
- Persistencia SQLite transaccional cuando aplique.
- Fallos aislados: una fuente/agente no detiene el resto.

## Integración

Se integra con `app/main.py`, `app/db.py` y el motor existente respetando el contrato de módulos y la SPA sin bundler.
