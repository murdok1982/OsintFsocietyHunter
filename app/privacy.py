"""Motor 16 — Privacy & Governance.

Facilita el cumplimiento; no afirma que garantice por sí solo el RGPD ni ninguna
otra norma. Cada caso declara finalidad, base, alcance, categorías, sensibilidad,
retención y restricciones. Las operaciones de redacción y borrado son auditables.
"""

from __future__ import annotations

import re
import time
from typing import Any, Iterable

from .db import db
from .intel_store import jdump, jload, log_audit, now, rows

SENSITIVITY = {"standard", "elevated", "sensitive", "restricted"}
REVIEW = {"pending", "approved", "rejected", "needs_changes"}

_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{7,}\d)(?!\d)")
_RUT = re.compile(r"\b\d{1,2}(?:\.\d{3}){2}-?[\dkK]\b")
_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_URL = re.compile(r"https?://[^\s\"'<>]+")


def set_policy(case_id: int, data: dict, *, actor: str = "local-analyst") -> dict:
    if not db.get_case(case_id):
        raise ValueError("Caso no encontrado")
    sensitivity = str(data.get("sensitivity") or "standard")
    if sensitivity not in SENSITIVITY:
        raise ValueError("Nivel de sensibilidad no válido")
    review = str(data.get("review_status") or "pending")
    if review not in REVIEW:
        raise ValueError("Estado de revisión no válido")
    retention_days = int(data.get("retention_days") or 365)
    if not 1 <= retention_days <= 3650:
        raise ValueError("Retención fuera de rango (1-3650 días)")
    record = {
        "case_id": case_id,
        "purpose": str(data.get("purpose") or "")[:2000],
        "legal_basis": str(data.get("legal_basis") or "")[:1000],
        "scope": str(data.get("scope") or "")[:2000],
        "justification": str(data.get("justification") or "")[:4000],
        "data_categories": list(data.get("data_categories") or [])[:50],
        "sensitivity": sensitivity,
        "retention_days": retention_days,
        "restrictions": list(data.get("restrictions") or [])[:50],
        "review_status": review,
    }

    def op():
        db.conn.execute(
            "INSERT INTO retention_policies(case_id, purpose, legal_basis, scope, justification, data_categories, "
            "sensitivity, retention_days, restrictions, review_status, created, updated) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(case_id) DO UPDATE SET purpose=excluded.purpose, legal_basis=excluded.legal_basis, "
            "scope=excluded.scope, justification=excluded.justification, data_categories=excluded.data_categories, "
            "sensitivity=excluded.sensitivity, retention_days=excluded.retention_days, "
            "restrictions=excluded.restrictions, review_status=excluded.review_status, updated=excluded.updated",
            (case_id, record["purpose"], record["legal_basis"], record["scope"], record["justification"],
             jdump(record["data_categories"]), sensitivity, record["retention_days"], jdump(record["restrictions"]),
             review, now(), now()),
        )
        log_audit(db.conn, case_id=case_id, actor=actor, action="privacy.policy.updated",
                  target=f"case:{case_id}", detail={"sensitivity": sensitivity, "review": review})

    with db.lock:
        op()
        db._commit()
    return get_policy(case_id)


def get_policy(case_id: int) -> dict:
    with db.lock:
        row = db.conn.execute("SELECT * FROM retention_policies WHERE case_id=?", (case_id,)).fetchone()
    if not row:
        return {"case_id": case_id, "configured": False,
                "recommendation": "Declarar finalidad, base legítima, alcance y retención antes de recopilar"}
    item = dict(row)
    item["data_categories"] = jload(item.get("data_categories"), [])
    item["restrictions"] = jload(item.get("restrictions"), [])
    item["configured"] = True
    item["compliance_note"] = "La plataforma facilita el cumplimiento; no lo garantiza por sí sola"
    return item


def retention_status(case_id: int) -> dict:
    policy = get_policy(case_id)
    if not policy.get("configured"):
        return {"case_id": case_id, "configured": False, "expired": False}
    updated = policy.get("updated") or policy.get("created") or now()
    deadline = float(updated) + int(policy["retention_days"]) * 86400
    return {
        "case_id": case_id,
        "configured": True,
        "updated": updated,
        "retention_days": policy["retention_days"],
        "deadline": deadline,
        "expired": now() > deadline,
        "days_left": round((deadline - now()) / 86400, 1),
    }


def redact_text(text: str, *, keep_urls: bool = False) -> dict:
    """Redacción determinista con recuento de sustituciones (no reversible)."""
    counts: dict[str, int] = {}

    def sub(name: str, pattern: re.Pattern, replacement: str, value: str) -> str:
        result, n = pattern.subn(replacement, value)
        if n:
            counts[name] = counts.get(name, 0) + n
        return result

    out = str(text or "")
    out = sub("email", _EMAIL, "[EMAIL_REDACTED]", out)
    out = sub("rut", _RUT, "[RUT_REDACTED]", out)
    out = sub("phone", _PHONE, "[PHONE_REDACTED]", out)
    out = sub("ip", _IPV4, "[IP_REDACTED]", out)
    if not keep_urls:
        out = sub("url", _URL, "[URL_REDACTED]", out)
    return {"text": out, "replacements": counts, "total": sum(counts.values())}


def scan_pii(case_id: int) -> dict:
    with db.lock:
        evidence = rows(db.conn, "SELECT id, content FROM evidence WHERE case_id=?", (case_id,))
        entities = rows(db.conn, "SELECT id, type, value FROM entities WHERE case_id=?", (case_id,))
    findings = []
    for item in evidence:
        redacted = redact_text(item["content"])
        if redacted["total"]:
            findings.append({"scope": "evidence", "id": item["id"], "replacements": redacted["replacements"]})
        if len(findings) >= 200:
            break
    personal = [e for e in entities if e["type"] in {"person", "email", "phone", "rut"}]
    return {
        "case_id": case_id,
        "evidence_with_pii": len(findings),
        "personal_entities": len(personal),
        "findings": findings[:200],
        "recommendation": "Aplicar minimización y valorar seudonimización antes de exportar",
    }


def minimize_export(case_id: int, *, redact: bool = True, pseudonymize: bool = False) -> dict:
    if not db.get_case(case_id):
        raise ValueError("Caso no encontrado")
    with db.lock:
        evidence = rows(db.conn, "SELECT id, entity_id, source, method, url, published_at, collected_at, sha256, "
                                 "content, verification, confidence FROM evidence WHERE case_id=?", (case_id,))
    out = []
    for item in evidence:
        if redact:
            item["content"] = redact_text(item["content"])["text"]
            if item.get("url"):
                item["url"] = redact_text(item["url"], keep_urls=False)["text"]
        if pseudonymize and item.get("entity_id"):
            item["entity_id"] = "anon-" + __import__("hashlib").sha256(item["entity_id"].encode()).hexdigest()[:12]
        out.append(item)
    return {
        "case_id": case_id,
        "evidence": out,
        "redacted": redact,
        "pseudonymized": pseudonymize,
        "note": "Exportación minimizada; conserva hashes de integridad del original",
    }


def log_case_access(case_id: int, actor: str, action: str) -> None:
    with db.lock:
        db.conn.execute("INSERT INTO case_access_log(case_id, actor, action, created) VALUES(?,?,?,?)",
                        (case_id, actor[:120], action[:80], now()))
        db._commit()


def access_history(case_id: int, limit: int = 100) -> list[dict]:
    with db.lock:
        return rows(db.conn, "SELECT * FROM case_access_log WHERE case_id=? ORDER BY created DESC LIMIT ?",
                    (case_id, min(limit, 1000)))


def delete_case_data(case_id: int, *, confirm: str, actor: str = "local-analyst") -> dict:
    """Borrado verificable. Exige confirmación explícita del nombre/ID del caso."""
    case = db.get_case(case_id)
    if not case:
        raise ValueError("Caso no encontrado")
    if confirm not in {str(case_id), case["name"]}:
        raise ValueError("Confirmación de borrado no válida")
    with db.lock:
        before = {
            "evidence": db.conn.execute("SELECT COUNT(*) AS n FROM evidence WHERE case_id=?", (case_id,)).fetchone()["n"],
            "entities": db.conn.execute("SELECT COUNT(*) AS n FROM entities WHERE case_id=?", (case_id,)).fetchone()["n"],
            "edges": db.conn.execute("SELECT COUNT(*) AS n FROM edges WHERE case_id=?", (case_id,)).fetchone()["n"],
            "jobs": db.conn.execute("SELECT COUNT(*) AS n FROM jobs WHERE case_id=?", (case_id,)).fetchone()["n"],
        }
        db.conn.execute("DELETE FROM hypothesis_evidence WHERE hypothesis_id IN "
                        "(SELECT id FROM hypotheses WHERE case_id=?)", (case_id,))
        for table in ("hypotheses", "entity_candidates", "temporal_relations", "graph_snapshots", "cti_indicators",
                      "infra_snapshots", "evidence_annotations", "evidence_checkpoints", "ai_runs",
                      "rag_chunks", "documents", "evidence", "jobs", "entities", "edges", "runs",
                      "retention_policies"):
            db.conn.execute(f"DELETE FROM {table} WHERE case_id=?", (case_id,))
        db.conn.execute("DELETE FROM evidence_access_log WHERE case_id=?", (case_id,))
        db.conn.execute("DELETE FROM case_access_log WHERE case_id=?", (case_id,))
        db.conn.execute("DELETE FROM cases WHERE id=?", (case_id,))
        log_audit(db.conn, case_id=None, actor=actor, action="privacy.case.deleted",
                  target=f"case:{case_id}", detail=before)
        db._commit()
        after = {
            "evidence": db.conn.execute("SELECT COUNT(*) AS n FROM evidence WHERE case_id=?", (case_id,)).fetchone()["n"],
            "entities": db.conn.execute("SELECT COUNT(*) AS n FROM entities WHERE case_id=?", (case_id,)).fetchone()["n"],
        }
    return {"case_id": case_id, "deleted": True, "before": before, "after": after,
            "verified": after["evidence"] == 0 and after["entities"] == 0}
