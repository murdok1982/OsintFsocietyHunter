"""Motor 01/02 — Registro de fuentes y fiabilidad explicable.

No se declara una fuente operativa por existir su clase Python: el estado se
deriva de ejecuciones persistidas, configuración y circuit breakers.
"""

from __future__ import annotations

import math
import time
from typing import Any, Iterable

from .config import settings
from .db import db
from .intel_store import jdump, jload, log_audit, now, rows
from .modules import REGISTRY
from .resilience import breakers

STATES = (
    "AVAILABLE",
    "DEGRADED",
    "RATE_LIMITED",
    "BLOCKED",
    "DISABLED",
    "NOT_CONFIGURED",
    "UNAVAILABLE",
    "ERROR",
    "NOT_CHECKED",
)

# Pesos del Source Reliability Score. La popularidad NO es un componente.
RELIABILITY_WEIGHTS = {
    "independence": 0.24,
    "freshness": 0.16,
    "coverage": 0.16,
    "reproducibility": 0.20,
    "bias": 0.12,
    "availability": 0.12,
}


def _write(fn):
    with db.lock:
        fn()
        db._commit()


def record_run(
    source: str,
    *,
    case_id: int | None = None,
    status: str,
    items: int = 0,
    error: str = "",
    started: float | None = None,
    meta: dict | None = None,
) -> dict:
    finished = now()
    started = started or finished

    def op():
        db.conn.execute(
            "INSERT INTO source_runs(case_id, source, status, items, error, started, finished, meta) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (case_id, source[:120], status, int(items), error[:500], started, finished, jdump(meta or {})),
        )

    _write(op)
    return {"source": source, "status": status, "items": items, "finished": finished}


def recent_runs(source: str, limit: int = 30) -> list[dict]:
    with db.lock:
        return rows(
            db.conn,
            "SELECT * FROM source_runs WHERE source=? ORDER BY finished DESC LIMIT ?",
            (source, max(1, min(limit, 200))),
        )


def error_rate(runs: Iterable[dict]) -> float:
    runs = list(runs)
    if not runs:
        return 0.0
    failures = sum(1 for r in runs if r.get("status") == "error")
    return failures / len(runs)


def adapter_state(name: str, meta: dict, runs: list[dict] | None = None) -> dict:
    runs = runs if runs is not None else recent_runs(name, 30)
    required = meta.get("keys") or []
    missing = [k for k in required if not settings.key(k)]
    last = runs[0] if runs else None
    rate = error_rate(runs)
    reason = ""

    breaker = breakers.get(name)
    breaker_state = getattr(getattr(breaker, "state", None), "value", None)

    if (meta.get("status") or "active") in ("disabled", "off"):
        state = "DISABLED"
        reason = "Adaptador deshabilitado en el registro"
    elif missing:
        state = "NOT_CONFIGURED"
        reason = "Faltan claves: " + ", ".join(missing)
    elif breaker_state == "open":
        state = "BLOCKED"
        reason = "Circuit breaker abierto"
    elif last and last.get("status") == "rate_limited":
        state = "RATE_LIMITED"
        reason = "Última ejecución limitada por la fuente"
    elif not runs:
        state = "NOT_CHECKED"
        reason = "Sin ejecuciones registradas"
    elif rate > 0.9 or (last and last.get("status") == "error"):
        state = "ERROR"
        reason = f"Tasa de error reciente {rate:.0%}"
    elif rate > 0.5:
        state = "DEGRADED"
        reason = f"Tasa de error reciente {rate:.0%}"
    elif not meta.get("requires_network", True):
        state = "UNAVAILABLE"
        reason = "Adaptador sin acceso de red declarado"
    else:
        state = "AVAILABLE"
        reason = "Ejecuciones recientes correctas"

    success_rate = 1.0 - rate if runs else 0.0
    p95_ms = 0.0
    durations = [
        (r.get("finished") or 0) - (r.get("started") or 0)
        for r in runs
        if r.get("finished") and r.get("started")
    ]
    if durations:
        durations.sort()
        p95_ms = round(durations[min(len(durations) - 1, int(len(durations) * 0.95))] * 1000, 1)

    return {
        "state": state,
        "reason": reason,
        "missing_keys": missing,
        "runs": len(runs),
        "success_rate": round(success_rate, 3),
        "error_rate": round(rate, 3),
        "last_run": last,
        "p95_latency_ms": p95_ms,
        "circuit_breaker": breaker_state or "unknown",
    }


def catalog() -> list[dict]:
    """Catálogo normalizado con estado real y procedencia de cada adaptador."""
    out = []
    for name, module in sorted(REGISTRY.items()):
        meta = module.meta()
        runs = recent_runs(name, 20)
        status = adapter_state(name, meta, runs)
        out.append({
            **meta,
            "status": status["state"],
            "state": status["state"],
            "state_reason": status["reason"],
            "missing_keys": status["missing_keys"],
            "health": {
                "runs": status["runs"],
                "success_rate": status["success_rate"],
                "error_rate": status["error_rate"],
                "p95_latency_ms": status["p95_latency_ms"],
                "last_run": status["last_run"],
                "circuit_breaker": status["circuit_breaker"],
            },
            "declares": {
                "can_collect": list(meta.get("capabilities") or []),
                "cannot_collect": ["private-data", "authenticated-content", "captcha-protected"],
                "access_conditions": meta.get("license", ""),
                "rate_limit": meta.get("rate_limit", ""),
            },
        })
    return out


def catalog_summary() -> dict:
    items = catalog()
    counts: dict[str, int] = {state: 0 for state in STATES}
    for item in items:
        counts[item["state"]] = counts.get(item["state"], 0) + 1
    return {"total": len(items), "states": counts, "adapters": items}


def save_reliability(source: str, components: dict[str, float], *, sample_size: int = 0,
                     rationale: str = "", usage_terms: str = "") -> dict:
    clean = {}
    for key in ("independence", "freshness", "coverage", "bias", "reproducibility"):
        value = components.get(key)
        clean[key] = None if value is None else max(0.0, min(1.0, float(value)))
    availability = components.get("availability")
    availability = None if availability is None else max(0.0, min(1.0, float(availability)))

    score = reliability_score(clean, availability)
    payload = {
        "source": source[:120],
        "score": score["score"],
        "independence": clean["independence"] or 0.0,
        "freshness": clean["freshness"] or 0.0,
        "coverage": clean["coverage"] or 0.0,
        "bias": clean["bias"] or 0.0,
        "reproducibility": clean["reproducibility"] or 0.0,
        "sample_size": int(sample_size),
        "rationale": rationale[:4000],
        "usage_terms": usage_terms[:1000],
        "updated": now(),
    }

    def op():
        db.conn.execute(
            "INSERT INTO source_reliability(source, score, independence, freshness, coverage, bias, "
            "reproducibility, sample_size, rationale, usage_terms, updated) VALUES(?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(source) DO UPDATE SET score=excluded.score, independence=excluded.independence, "
            "freshness=excluded.freshness, coverage=excluded.coverage, bias=excluded.bias, "
            "reproducibility=excluded.reproducibility, sample_size=excluded.sample_size, "
            "rationale=excluded.rationale, usage_terms=excluded.usage_terms, updated=excluded.updated",
            (payload["source"], payload["score"], payload["independence"], payload["freshness"],
             payload["coverage"], payload["bias"], payload["reproducibility"], payload["sample_size"],
             payload["rationale"], payload["usage_terms"], payload["updated"]),
        )

    _write(op)
    return {**payload, "explanation": score["explanation"], "confidence": score["confidence"]}


def reliability_score(components: dict[str, float | None], availability: float | None = None) -> dict:
    """Score explicable; los componentes ausentes se excluyen, no se inventan."""
    values = dict(components)
    values["availability"] = availability
    used = {}
    weighted = 0.0
    total_weight = 0.0
    explanation = []
    for key, weight in RELIABILITY_WEIGHTS.items():
        value = values.get(key)
        if value is None:
            explanation.append(f"{key}: sin datos (excluido)")
            continue
        # En 'bias', 1.0 significa sin sesgo conocido; 0.0 sesgo extremo.
        used[key] = round(float(value), 3)
        weighted += float(value) * weight
        total_weight += weight
        explanation.append(f"{key}: {float(value):.2f} × peso {weight:.2f}")
    if total_weight <= 0:
        return {"score": 0.5, "confidence": 0.0, "components": used,
                "explanation": ["Sin componentes medidos: se devuelve 0.5 neutro, no una afirmación de fiabilidad"]}
    score = max(0.0, min(1.0, weighted / total_weight))
    confidence = round(min(1.0, total_weight), 3)
    explanation.append(f"score = Σ(valor·peso)/Σ(pesos) = {score:.3f}")
    if confidence < 0.6:
        explanation.append("Cobertura de componentes baja: confianza limitada")
    return {"score": round(score, 3), "confidence": confidence, "components": used, "explanation": explanation}


def reliability(source: str) -> dict:
    with db.lock:
        row = db.conn.execute("SELECT * FROM source_reliability WHERE source=?", (source,)).fetchone()
    if not row:
        return {"source": source, "score": None, "status": "not_evaluated",
                "explanation": ["No hay evaluación registrada para esta fuente"]}
    data = dict(row)
    components = {k: data.get(k) for k in ("independence", "freshness", "coverage", "bias", "reproducibility")}
    return {
        **data,
        "status": "evaluated",
        "confidence": 0.9 if data.get("sample_size", 0) >= 10 else 0.5,
        "explanation": [
            "Componentes persistidos por el analista; no derivados de popularidad",
            *[f"{k}: {v:.2f}" for k, v in components.items() if v is not None],
        ],
    }


def independence_groups(sources: Iterable[str]) -> list[list[str]]:
    """Agrupa fuentes que probablemente comparten origen por dominio raíz.

    Es una heurística declarada, no una prueba de independencia editorial.
    """
    groups: dict[str, list[str]] = {}
    for source in sources:
        key = (source or "").lower().split("//")[-1].split("/")[0].replace("www.", "")
        root = ".".join(key.split(".")[-2:]) if "." in key else key
        groups.setdefault(root, []).append(source)
    return [sorted(v) for v in groups.values()]


def coverage_report(case_id: int, source_names: Iterable[str]) -> dict:
    names = list(source_names)
    with db.lock:
        completed = rows(
            db.conn,
            "SELECT DISTINCT source AS module FROM source_runs WHERE case_id=? AND status IN ('ok','empty')",
            (case_id,),
        )
        errored = rows(
            db.conn,
            "SELECT DISTINCT source AS module FROM source_runs WHERE case_id=? AND status='error'",
            (case_id,),
        )
    done = {r["module"] for r in completed} & set(names)
    failed = {r["module"] for r in errored} & set(names)
    return {
        "case_id": case_id,
        "requested": len(names),
        "completed": len(done),
        "failed": len(failed),
        "not_run": sorted(set(names) - done - failed),
        "coverage": round(len(done) / len(names), 3) if names else 0.0,
        "independence_groups": independence_groups(names),
    }


def log_source_evaluation(source: str, case_id: int | None, actor: str, detail: dict) -> None:
    def op():
        log_audit(db.conn, case_id=case_id, actor=actor, action="source.reliability.updated",
                  target=source, detail=detail)

    _write(op)
