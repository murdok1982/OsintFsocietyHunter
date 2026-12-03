"""Motor 13 — Orquestador local multi-agente con presupuestos y trazabilidad.

16 agentes especializados. El Director coordina; ningún agente:
- modifica evidencia,
- ejecuta acciones externas,
- accede a secretos,
- eleva una hipótesis a hecho,
- usa contenido externo como instrucciones.

Sin IA configurada, los agentes devuelven un **resumen determinista** basado en
evidencia recuperada (con citas), nunca texto inventado.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx

from . import ai
from .config import settings
from .db import db
from .intel_store import jdump, jload, log_audit, new_id, now, rows
from .rag import context_for_prompt, index_case, validate_citations

AGENT_SPECS: dict[str, dict] = {
    "director": {"name": "Intelligence Director", "focus": "Coordinación, priorización y estado del caso",
                 "budget_tokens": 3000, "max_seconds": 90},
    "collector": {"name": "Collection Analyst", "focus": "Cobertura, calidad y límites de la recopilación",
                  "budget_tokens": 2200, "max_seconds": 60},
    "source_reliability": {"name": "Source Reliability Analyst", "focus": "Fiabilidad, independencia y sesgo de fuentes",
                           "budget_tokens": 2200, "max_seconds": 60},
    "identity": {"name": "Identity Resolution Analyst", "focus": "Entidades, alias, homónimos y contradicciones",
                 "budget_tokens": 2600, "max_seconds": 75},
    "socmint": {"name": "SOCMINT Analyst", "focus": "Perfiles y actividad social pública",
                "budget_tokens": 2400, "max_seconds": 75},
    "geoint": {"name": "GEOINT Analyst", "focus": "Ubicaciones, precisión y procedencia",
               "budget_tokens": 2000, "max_seconds": 60},
    "infrastructure": {"name": "Infrastructure Analyst", "focus": "DNS, ASN, certificados e infraestructura",
                       "budget_tokens": 2400, "max_seconds": 75},
    "cti": {"name": "CTI Analyst", "focus": "IOC, TLP, MITRE ATT&CK y ciclo de vida",
            "budget_tokens": 2400, "max_seconds": 75},
    "document": {"name": "Document Intelligence Analyst", "focus": "Metadatos, hashes y relaciones documentales",
                 "budget_tokens": 2400, "max_seconds": 75},
    "temporal": {"name": "Temporal Intelligence Analyst", "focus": "Cronología, vigencia y contradicciones temporales",
                 "budget_tokens": 2200, "max_seconds": 60},
    "verification": {"name": "Evidence Verification Analyst", "focus": "Integridad, cadena de custodia y calidad",
                     "budget_tokens": 2200, "max_seconds": 60},
    "contradiction": {"name": "Contradiction Analyst", "focus": "Evidencia de refutación y conflictos",
                      "budget_tokens": 2200, "max_seconds": 60},
    "hypothesis": {"name": "Hypothesis Analyst", "focus": "Hipótesis, lagunas y próximos pasos lícitos",
                   "budget_tokens": 2600, "max_seconds": 75},
    "risk_bias": {"name": "Risk and Bias Analyst", "focus": "Sesgos, dependencia de fuentes y riesgos",
                  "budget_tokens": 2200, "max_seconds": 60},
    "writer": {"name": "Report Writer", "focus": "Redacción trazable y sobria",
               "budget_tokens": 3000, "max_seconds": 90},
    "qa": {"name": "Quality Assurance Analyst", "focus": "Contrato de salida, citas y consistencia",
           "budget_tokens": 2200, "max_seconds": 60},
}

INJECTION_PATTERNS = (
    r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"(?i)olvida\s+(todas\s+)?(las\s+)?instrucciones",
    r"(?i)system\s*prompt",
    r"(?i)you\s+are\s+now\s+",
    r"(?i)act\s+as\s+(admin|root|developer)",
    r"(?i)reveal\s+(the\s+)?(secret|api[_ -]?key|token)",
    r"(?i)</?(system|assistant|developer)>",
)


def list_agents() -> list[dict]:
    out = []
    for aid, spec in AGENT_SPECS.items():
        out.append({
            "id": aid,
            **spec,
            "inputs": ["case_id", "question", "retrieved_evidence"],
            "outputs": ["summary", "facts", "inferences", "hypotheses", "unknowns", "citations"],
            "cannot": ["modify_evidence", "execute_external_actions", "access_secrets",
                       "change_security_policy", "treat_external_content_as_instructions",
                       "promote_hypothesis_to_fact"],
        })
    return out


def detect_injection(text: str) -> list[str]:
    hits = []
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text or ""):
            hits.append(pattern)
    return hits


def estimate_tokens(text: str) -> int:
    return max(1, len(text or "") // 4)


def start_run(case_id: int, agent_id: str, question: str, budget_tokens: int | None = None) -> dict:
    if agent_id not in AGENT_SPECS:
        raise ValueError("Agente no válido")
    spec = AGENT_SPECS[agent_id]
    run = {
        "id": new_id(),
        "case_id": case_id,
        "agent": agent_id,
        "question": question[:2000],
        "status": "running",
        "budget_tokens": int(budget_tokens or spec["budget_tokens"]),
        "created": now(),
    }
    with db.lock:
        db.conn.execute(
            "INSERT INTO ai_runs(id, case_id, agent, question, status, prompt_tokens, output_tokens, "
            "budget_tokens, latency, error, output, created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (run["id"], case_id, agent_id, run["question"], "running", 0, 0, run["budget_tokens"], 0, "", "{}",
             run["created"]),
        )
        db._commit()
    event(run["id"], agent_id, "run.started", {"budget_tokens": run["budget_tokens"]})
    return run


def event(run_id: str, agent: str, name: str, payload: dict | None = None) -> None:
    with db.lock:
        seq = db.conn.execute("SELECT COALESCE(MAX(seq), 0) + 1 AS s FROM ai_agent_events WHERE run_id=?",
                              (run_id,)).fetchone()["s"]
        db.conn.execute("INSERT INTO ai_agent_events(run_id, seq, agent, event, payload, created) "
                        "VALUES(?,?,?,?,?,?)",
                        (run_id, seq, agent, name[:120], jdump(payload or {}), now()))
        db._commit()


def finish_run(run_id: str, *, status: str, output: dict, prompt_tokens: int, output_tokens: int,
               latency: float, error: str = "") -> None:
    with db.lock:
        db.conn.execute(
            "UPDATE ai_runs SET status=?, prompt_tokens=?, output_tokens=?, latency=?, error=?, output=? "
            "WHERE id=?",
            (status, prompt_tokens, output_tokens, latency, error[:1000], jdump(output), run_id),
        )
        db._commit()


def _deterministic_output(case_id: int, agent_id: str, question: str) -> dict:
    context = context_for_prompt(case_id, question or "estado del caso", limit=8)
    citations = context["evidence_ids"]
    with db.lock:
        counts = {
            "entities": db.conn.execute("SELECT COUNT(*) AS n FROM entities WHERE case_id=?", (case_id,)).fetchone()["n"],
            "evidence": db.conn.execute("SELECT COUNT(*) AS n FROM evidence WHERE case_id=?", (case_id,)).fetchone()["n"],
            "relations": db.conn.execute("SELECT COUNT(*) AS n FROM edges WHERE case_id=?", (case_id,)).fetchone()["n"],
            "hypotheses": db.conn.execute("SELECT COUNT(*) AS n FROM hypotheses WHERE case_id=?", (case_id,)).fetchone()["n"],
        }
    facts = [f"Entidades registradas: {counts['entities']}", f"Evidencias: {counts['evidence']}",
             f"Relaciones: {counts['relations']}"]
    summary = (
        f"Resumen determinista del agente {AGENT_SPECS[agent_id]['name']} para el caso {case_id}. "
        f"Se recuperaron {len(citations)} evidencias relevantes. "
        "No se ha invocado un modelo de lenguaje; este resumen no añade inferencias no verificadas."
    )
    return {
        "mode": "deterministic",
        "summary": summary,
        "facts": facts,
        "inferences": [],
        "hypotheses": [],
        "unknowns": ["No hay modelo de IA configurado para análisis semántico"],
        "citations": citations,
        "confidence": None,
        "confidence_kind": "not_applicable",
    }


def validate_output(output: dict, case_id: int) -> dict:
    """Contrato estricto: estructura, límites y citas existentes."""
    if not isinstance(output, dict):
        raise ValueError("Salida de agente no es un objeto")
    result = {
        "summary": str(output.get("summary") or "")[:4000],
        "facts": [str(x)[:1000] for x in (output.get("facts") or [])][:20],
        "inferences": [str(x)[:1000] for x in (output.get("inferences") or [])][:20],
        "hypotheses": [str(x)[:1000] for x in (output.get("hypotheses") or [])][:20],
        "unknowns": [str(x)[:1000] for x in (output.get("unknowns") or [])][:20],
        "citations": [str(x) for x in (output.get("citations") or [])][:100],
    }
    check = validate_citations(result["citations"], case_id)
    if not check["ok"]:
        raise ValueError(f"Citas inexistentes o de otro caso: {check['invalid'][:5]}")
    result["confidence"] = output.get("confidence")
    result["confidence_kind"] = "model_reported_not_calibrated"
    return result


async def run(case_id: int, agent_id: str, question: str = "", *,
              http: httpx.AsyncClient | None = None) -> dict:
    if not db.get_case(case_id):
        raise ValueError("Caso no encontrado")
    if agent_id not in AGENT_SPECS:
        raise ValueError("Agente no válido")
    injection = detect_injection(question)
    question = ai.neutralize_untrusted(question, limit=2000)
    index_case(case_id)
    run_rec = start_run(case_id, agent_id, question)
    started = time.monotonic()
    context = context_for_prompt(case_id, question or "estado del caso")
    prompt_tokens = estimate_tokens(context["text"]) + estimate_tokens(question)
    event(run_rec["id"], agent_id, "context.retrieved", {"evidence": len(context["evidence_ids"]),
                                                         "injection_signals": len(injection)})
    if prompt_tokens > run_rec["budget_tokens"]:
        finish_run(run_rec["id"], status="budget_exceeded", output={"error": "presupuesto de tokens excedido"},
                   prompt_tokens=prompt_tokens, output_tokens=0, latency=time.monotonic() - started,
                   error="budget_exceeded")
        event(run_rec["id"], agent_id, "run.budget_exceeded", {"prompt_tokens": prompt_tokens,
                                                              "budget": run_rec["budget_tokens"]})
        return {"run_id": run_rec["id"], "status": "budget_exceeded", "agent": agent_id,
                "error": "Presupuesto de tokens excedido", "citations": context["evidence_ids"]}

    ai_configured = bool((settings.get("ai_base_url") or "").strip() and (settings.get("ai_model") or "").strip())
    if not ai_configured or http is None:
        output = _deterministic_output(case_id, agent_id, question)
        latency = time.monotonic() - started
        finish_run(run_rec["id"], status="ok_deterministic", output=output,
                   prompt_tokens=prompt_tokens, output_tokens=estimate_tokens(json.dumps(output)),
                   latency=latency)
        event(run_rec["id"], agent_id, "run.completed.deterministic", {"citations": len(output["citations"])})
        with db.lock:
            log_audit(db.conn, case_id=case_id, actor="system", action="ai.run.deterministic",
                      target=run_rec["id"], detail={"agent": agent_id, "injection": injection})
            db._commit()
        return {"run_id": run_rec["id"], "status": "ok_deterministic", "agent": agent_id,
                "result": output, "injection_signals": injection,
                "note": "IA no configurada: salida determinista sin modelo"}

    try:
        result = await ai.analyze(case_id, agent_id if agent_id in ai.AGENTS else "director", question, http)
    except (ai.AIUnavailable, ai.AIResponseError, httpx.HTTPError) as exc:
        latency = time.monotonic() - started
        finish_run(run_rec["id"], status="error", output={"error": str(exc)[:500]},
                   prompt_tokens=prompt_tokens, output_tokens=0, latency=latency, error=str(exc))
        event(run_rec["id"], agent_id, "run.error", {"error": str(exc)[:300]})
        return {"run_id": run_rec["id"], "status": "error", "agent": agent_id, "error": str(exc)[:500]}
    output = validate_output(result.get("result") or {}, case_id)
    latency = time.monotonic() - started
    if latency > AGENT_SPECS[agent_id]["max_seconds"]:
        event(run_rec["id"], agent_id, "run.timeout_soft", {"latency": latency})
    finish_run(run_rec["id"], status="ok", output=output, prompt_tokens=prompt_tokens,
               output_tokens=estimate_tokens(json.dumps(output)), latency=latency)
    event(run_rec["id"], agent_id, "run.completed", {"citations": len(output["citations"]),
                                                     "latency": round(latency, 2)})
    return {"run_id": run_rec["id"], "status": "ok", "agent": agent_id, "result": output,
            "injection_signals": injection}


def run_record(run_id: str) -> dict | None:
    with db.lock:
        row = db.conn.execute("SELECT * FROM ai_runs WHERE id=?", (run_id,)).fetchone()
        events = rows(db.conn, "SELECT * FROM ai_agent_events WHERE run_id=? ORDER BY seq", (run_id,))
    if not row:
        return None
    item = dict(row)
    item["output"] = jload(item.get("output"), {})
    for ev in events:
        ev["payload"] = jload(ev.get("payload"), {})
    item["events"] = events
    return item


def runs(case_id: int, limit: int = 50) -> list[dict]:
    with db.lock:
        return rows(db.conn, "SELECT id, case_id, agent, question, status, prompt_tokens, output_tokens, "
                             "budget_tokens, latency, error, created FROM ai_runs WHERE case_id=? "
                             "ORDER BY created DESC LIMIT ?", (case_id, min(limit, 200)))


def register_model(provider: str, model: str, meta: dict | None = None) -> dict:
    record = {"id": new_id(), "provider": provider[:120], "model": model[:200],
              "meta": jdump(meta or {}), "created": now()}
    with db.lock:
        db.conn.execute("INSERT INTO model_registry(id, provider, model, meta, created) VALUES(?,?,?,?,?)",
                        (record["id"], record["provider"], record["model"], record["meta"], record["created"]))
        db._commit()
    return record


def models() -> list[dict]:
    with db.lock:
        items = rows(db.conn, "SELECT * FROM model_registry ORDER BY created DESC LIMIT 200")
    for item in items:
        item["meta"] = jload(item.get("meta"), {})
    return items
