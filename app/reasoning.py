"""Motor 12 — Intelligence Reasoning.

Genera y evalúa hipótesis con evidencia de apoyo, refutación, información
ausente, sesgos y dependencia de fuentes. La confianza es **heurística** y se
etiqueta como tal: el motor no convierte una coincidencia en hecho ni presenta
una cifra del LLM como probabilidad calibrada.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable

from .correlation import correlate
from .db import db
from .graph_intel import shared_infrastructure
from .intel_store import jdump, jload, log_audit, new_id, now, rows


def _evidence_by_entities(case_id: int, entity_ids: Iterable[str]) -> list[str]:
    mapping = db.evidence_ids_by_entity(case_id)
    out: list[str] = []
    for eid in entity_ids:
        out.extend(mapping.get(eid, []))
    return list(dict.fromkeys(out))


def _source_concentration(evidence_ids: Iterable[str]) -> dict:
    sources = Counter()
    for eid in evidence_ids:
        item = db.get_evidence(eid)
        if item:
            sources[item["source"]] += 1
    total = sum(sources.values()) or 1
    top, count = sources.most_common(1)[0] if sources else ("", 0)
    return {
        "sources": dict(sources.most_common(10)),
        "distinct": len(sources),
        "top_source": top,
        "top_share": round(count / total, 3),
        "dependent": count / total > 0.7 and len(sources) < 2,
    }


def _confidence(support: int, contradict: int, *, independent_sources: int,
                temporal_consistency: bool, missing: int) -> dict:
    base = 0.20 + 0.10 * min(support, 5) - 0.12 * min(contradict, 4)
    base += 0.05 * min(independent_sources, 3)
    if not temporal_consistency:
        base -= 0.08
    base -= 0.02 * min(missing, 5)
    score = round(max(0.02, min(0.85, base)), 3)
    return {
        "confidence": score,
        "kind": "heuristic",
        "explanation": [
            f"Evidencias de apoyo: {support}",
            f"Evidencias contradictorias: {contradict}",
            f"Fuentes independientes: {independent_sources}",
            f"Consistencia temporal: {'sí' if temporal_consistency else 'no'}",
            f"Lagunas identificadas: {missing}",
            "No es una probabilidad estadísticamente calibrada; se etiqueta como heurística",
        ],
    }


def _upsert(case_id: int, statement: str, *, status: str, support: list[str], contradict: list[str],
            missing: list[str], biases: list[str], rationale: str, confidence: dict) -> dict:
    with db.lock:
        existing = db.conn.execute("SELECT id FROM hypotheses WHERE case_id=? AND statement=?",
                                   (case_id, statement)).fetchone()
    hid = existing["id"] if existing else new_id()
    record = {
        "id": hid,
        "case_id": case_id,
        "statement": statement,
        "status": status,
        "confidence": confidence["confidence"],
        "confidence_kind": confidence["kind"],
        "rationale": rationale,
        "support": support,
        "contradict": contradict,
        "missing": missing,
        "biases": biases,
        "created": now(),
        "updated": now(),
    }

    def op():
        db.conn.execute(
            "INSERT INTO hypotheses(id, case_id, statement, status, confidence, confidence_kind, rationale, "
            "support, contradict, missing, biases, created, updated) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET status=excluded.status, confidence=excluded.confidence, "
            "confidence_kind=excluded.confidence_kind, rationale=excluded.rationale, support=excluded.support, "
            "contradict=excluded.contradict, missing=excluded.missing, biases=excluded.biases, updated=excluded.updated",
            (hid, case_id, statement, status, confidence["confidence"], confidence["kind"], rationale,
             jdump(support), jdump(contradict), jdump(missing), jdump(biases), record["created"], record["updated"]),
        )
        db.conn.execute("DELETE FROM hypothesis_evidence WHERE hypothesis_id=?", (hid,))
        for eid in support:
            db.conn.execute("INSERT OR IGNORE INTO hypothesis_evidence(hypothesis_id, evidence_id, stance, weight) "
                            "VALUES(?,?,?,?)", (hid, eid, "support", 0.6))
        for eid in contradict:
            db.conn.execute("INSERT OR IGNORE INTO hypothesis_evidence(hypothesis_id, evidence_id, stance, weight) "
                            "VALUES(?,?,?,?)", (hid, eid, "contradict", 0.6))

    with db.lock:
        op()
        db._commit()
    return record


def generate_hypotheses(case_id: int) -> dict:
    intel = correlate(case_id)
    relations = intel.get("relations", [])
    generated = []

    # 1. Infraestructura compartida entre identidades.
    for item in shared_infrastructure(case_id)[:10]:
        entities = item["linked_identities"]
        support = _evidence_by_entities(case_id, entities)
        concentration = _source_concentration(support)
        confidence = _confidence(
            len(support), 0, independent_sources=concentration["distinct"],
            temporal_consistency=True, missing=1,
        )
        biases = []
        if concentration["dependent"]:
            biases.append("Dependencia de una única fuente")
        if len(support) == 0:
            biases.append("Hipótesis sin evidencia persistida")
        statement = (
            f"Las identidades vinculadas a {item['label']} podrían estar relacionadas, "
            "pero compartir infraestructura no lo demuestra"
        )
        generated.append(_upsert(
            case_id, statement, status="hypothesis", support=support, contradict=[],
            missing=["Base legítima para atribuir las identidades", "Evidencia directa de autoría",
                     "Confirmación independiente de la relación"],
            biases=biases,
            rationale=(
                f"Infraestructura compartida ({item['count']} identidades). "
                f"{item['note']}. Confianza heurística, no probabilidad calibrada."
            ),
            confidence=confidence,
        ))

    # 2. Alias similares con contradicción potencial.
    for rel in relations:
        if rel.get("type") not in {"uses_alias", "posible_misma_entidad"}:
            continue
        support = rel.get("evidence", [])
        concentration = _source_concentration(support)
        confidence = _confidence(len(support), 1, independent_sources=concentration["distinct"],
                                 temporal_consistency=True, missing=2)
        generated.append(_upsert(
            case_id,
            f"Los alias en {rel['src']} y {rel['dst']} podrían pertenecer a la misma entidad; requiere revisión humana",
            status="hypothesis", support=support,
            contradict=["La similitud de alias por sí sola no acredita identidad"],
            missing=["Identificador fuerte compartido", "Revisión humana del candidato"],
            biases=["Riesgo de homónimo"] if "alias" in rel.get("method", "") else [],
            rationale=rel.get("explanation", ""),
            confidence=confidence,
        ))

    # 3. Contradicciones temporales.
    from .temporal_intel import contradictions

    for contradiction in contradictions(case_id)[:10]:
        generated.append(_upsert(
            case_id,
            f"Existe una inconsistencia temporal ({contradiction['type']}) que debe resolverse antes de concluir",
            status="hypothesis", support=[], contradict=[contradiction["relation_id"]],
            missing=["Fecha verificada de forma independiente"],
            biases=["Posible error de fecha estimada"],
            rationale=contradiction["detail"],
            confidence=_confidence(0, 1, independent_sources=0, temporal_consistency=False, missing=1),
        ))

    log_audit(db.conn, case_id=case_id, actor="system", action="reasoning.hypotheses.generated",
              target=f"case:{case_id}", detail={"count": len(generated)})
    return {"case_id": case_id, "generated": len(generated), "hypotheses": [h["id"] for h in generated]}


def list_hypotheses(case_id: int) -> list[dict]:
    with db.lock:
        items = rows(db.conn, "SELECT * FROM hypotheses WHERE case_id=? ORDER BY updated DESC", (case_id,))
    for item in items:
        support = jload(item.get("support"), [])
        contradict = jload(item.get("contradict"), [])
        item["support"] = [db.get_evidence(e) for e in support if db.get_evidence(e)]
        item["contradict"] = [db.get_evidence(e) for e in contradict if db.get_evidence(e)]
        item["missing"] = jload(item.get("missing"), [])
        item["biases"] = jload(item.get("biases"), [])
        item["explanation"] = _explain(item)
    return items


def get_hypothesis(case_id: int, hypothesis_id: str) -> dict:
    for item in list_hypotheses(case_id):
        if item["id"] == hypothesis_id:
            return item
    raise KeyError("Hipótesis no encontrada")


def _explain(item: dict) -> dict:
    support = item.get("support") or []
    contradict = item.get("contradict") or []
    return {
        "why": item.get("rationale", ""),
        "support_count": len(support),
        "contradiction_count": len(contradict),
        "uncertainty": "Alta" if item.get("confidence", 0) < 0.4 else "Media" if item.get("confidence", 0) < 0.65 else "Limitada",
        "status_meaning": {
            "hypothesis": "Propuesta no verificada",
            "supported": "Con evidencia de apoyo, aún no verificada",
            "verified": "Verificada por revisión humana con evidencia suficiente",
            "refuted": "Refutada por evidencia contradictoria",
        }.get(item.get("status"), item.get("status")),
        "caveat": "La confianza es heurística; no se presenta como probabilidad calibrada",
    }


def review_hypothesis(case_id: int, hypothesis_id: str, status: str, *, reviewer: str,
                      note: str = "") -> dict:
    allowed = {"hypothesis", "supported", "verified", "refuted"}
    if status not in allowed:
        raise ValueError("Estado de hipótesis no válido")

    def op():
        db.conn.execute("UPDATE hypotheses SET status=?, updated=? WHERE case_id=? AND id=?",
                        (status, now(), case_id, hypothesis_id))
        log_audit(db.conn, case_id=case_id, actor=reviewer, action=f"reasoning.hypothesis.{status}",
                  target=hypothesis_id, detail={"note": note[:1000]})

    with db.lock:
        op()
        db._commit()
    return get_hypothesis(case_id, hypothesis_id)


def next_steps(case_id: int) -> list[str]:
    steps = []
    with db.lock:
        hypotheses = rows(db.conn, "SELECT * FROM hypotheses WHERE case_id=? AND status IN ('hypothesis','supported')",
                          (case_id,))
    for hyp in hypotheses:
        for gap in jload(hyp.get("missing"), [])[:3]:
            steps.append(f"Obtener de forma lícita: {gap} (hipótesis {hyp['id']})")
    if not steps:
        steps.append("Revisar manualmente las hipótesis verificadas y documentar limitaciones")
    steps.append("Registrar la base legítima y la finalidad antes de ampliar la recopilación")
    return list(dict.fromkeys(steps))
