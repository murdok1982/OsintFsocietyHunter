"""Motor 03 — Entity Resolution explicable y con revisión humana.

Reglas duras
------------
- Una coincidencia de alias, nombre, foto o infraestructura NUNCA confirma identidad.
- Los candidatos se persisten con features y estado `candidate`/`needs_review`.
- Solo una acción humana explícita puede marcar `confirmed`.
- Las contradicciones se guardan y restan confianza.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from collections import defaultdict
from typing import Iterable

from .db import db
from .intel_store import jdump, jload, log_audit, new_id, now, rows

STATUSES = {"candidate", "needs_review", "confirmed", "rejected"}
IDENTITY_TYPES = {"username", "person", "email", "phone", "account"}
STRONG_IDENTIFIERS = {"email", "phone"}
STRONG_KEY_ALIASES = {"email", "e-mail", "correo", "phone", "teléfono", "telefono", "móvil", "movil"}
_WS = re.compile(r"\s+")
_ALIAS_NOISE = re.compile(r"[_\-.]+")
_HOMONYM_HINTS = {"oficial", "real", "original", "backup", "team", "soporte", "support"}


def normalize_text(value: str) -> str:
    """NFKC + casefold + eliminación de diacríticos, sin colapsar identidades."""
    text = unicodedata.normalize("NFKC", str(value or ""))
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return _WS.sub(" ", text.casefold()).strip()


def alias_variants(value: str) -> list[str]:
    base = normalize_text(value).lstrip("@")
    compact = _ALIAS_NOISE.sub("", base)
    tokens = [t for t in re.split(r"[\s._\-]+", base) if t]
    variants = {base, compact, "".join(tokens)}
    if tokens:
        variants.add(tokens[0])
        variants.add("".join(t[0] for t in tokens))
        for sep in ("_", ".", "-"):
            variants.add(sep.join(tokens))
    return sorted(v for v in variants if len(v) >= 3)


def similarity(a: str, b: str) -> tuple[float, str]:
    na, nb = normalize_text(a), normalize_text(b)
    if not na or not nb:
        return 0.0, "vacío"
    if na == nb:
        return 1.0, "exacto"
    ratio = difflib.SequenceMatcher(None, na, nb).ratio()
    sa, sb = set(alias_variants(na)), set(alias_variants(nb))
    shared = sa & sb
    if shared:
        return min(0.95, 0.74 + 0.04 * len(max(shared, key=len))), f"variante compartida: {sorted(shared)[0]}"
    tokens_a, tokens_b = set(na.split()), set(nb.split())
    if tokens_a and tokens_b:
        jaccard = len(tokens_a & tokens_b) / len(tokens_a | tokens_b)
        ratio = max(ratio, (ratio + jaccard) / 2)
    # Un prefijo común corto no debe elevar la confianza.
    prefix = 0
    for ca, cb in zip(na, nb):
        if ca != cb:
            break
        prefix += 1
    if prefix < 4:
        ratio *= 0.85
    return round(max(0.0, min(1.0, ratio)), 3), f"secuencia {ratio:.2f}, prefijo {prefix}"


def _shared_attrs(a: dict, b: dict) -> dict:
    attrs_a, attrs_b = a.get("attrs") or {}, b.get("attrs") or {}
    shared: dict[str, list] = {}
    for key in set(attrs_a) & set(attrs_b):
        if key.startswith("_"):
            continue
        va, vb = attrs_a[key], attrs_b[key]
        if isinstance(va, (str, int, float)) and isinstance(vb, (str, int, float)):
            if normalize_text(str(va)) == normalize_text(str(vb)) and str(va).strip():
                shared.setdefault(key, []).append(va)
        elif isinstance(va, list) and isinstance(vb, list):
            common = {normalize_text(str(x)) for x in va} & {normalize_text(str(x)) for x in vb}
            if common:
                shared.setdefault(key, sorted(common))
    return shared


def score_candidate(a: dict, b: dict) -> dict:
    if a["id"] == b["id"]:
        return {"eligible": False, "reason": "misma entidad"}
    if a.get("type") != b.get("type") and {a.get("type"), b.get("type")} - {"username", "account"}:
        return {"eligible": False, "reason": "tipos no comparables"}
    text_score, why = similarity(a.get("value", ""), b.get("value", ""))
    shared = _shared_attrs(a, b)
    strong = sum(1 for key in shared if key.lower() in STRONG_KEY_ALIASES)
    if a.get("type") == b.get("type") == "email" and normalize_text(a.get("value", "")) == normalize_text(b.get("value", "")):
        strong = max(strong, 1)
    if a.get("type") == b.get("type") == "phone" and normalize_text(a.get("value", "")) == normalize_text(b.get("value", "")):
        strong = max(strong, 1)
    weak = max(0, len(shared) - strong)
    contradiction = False
    reasons: list[str] = []

    if text_score < 0.62 and not strong:
        return {"eligible": False, "reason": f"similitud insuficiente ({text_score:.2f})"}

    # Homónimos: mismo nombre normalizado, sin identificador fuerte compartido.
    same_norm = normalize_text(a.get("value", "")) == normalize_text(b.get("value", ""))
    if same_norm and not strong:
        contradiction = True
        reasons.append("Mismo alias normalizado sin identificador fuerte compartido: posible homónimo")

    if a.get("type") in ("person", "username") and not strong:
        reasons.append("Coincidencia nominal/alias: no es identidad confirmada")

    score = 0.18 + 0.52 * text_score + 0.18 * min(strong, 2) + 0.05 * min(weak, 3)
    if contradiction:
        score -= 0.08
    score = round(max(0.05, min(0.95, score)), 3)

    features = {
        "text_similarity": text_score,
        "text_reason": why,
        "shared_attributes": shared,
        "strong_identifiers_shared": strong,
        "weak_attributes_shared": weak,
        "same_normalized_alias": same_norm,
        "homonym_risk": contradiction,
        "types": [a.get("type"), b.get("type")],
    }
    return {
        "eligible": True,
        "score": score,
        "features": features,
        "reasons": reasons or ["Coincidencia textual"],
        "method": "text+attributes",
    }


def _entity_pairs(entities: list[dict]) -> Iterable[tuple[dict, dict]]:
    buckets: dict[str, list[dict]] = defaultdict(list)
    for ent in entities:
        if ent.get("type") not in IDENTITY_TYPES:
            continue
        norm = normalize_text(ent.get("value", ""))
        if len(norm) >= 3:
            buckets[norm[:1]].append(ent)
    for bucket in buckets.values():
        bucket = bucket[:250]
        for i in range(len(bucket)):
            for j in range(i + 1, len(bucket)):
                yield bucket[i], bucket[j]


def generate_candidates(case_id: int, *, min_score: float = 0.55, persist: bool = True) -> list[dict]:
    graph = db.graph(case_id)
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for a, b in _entity_pairs(graph["entities"]):
        result = score_candidate(a, b)
        if not result.get("eligible") or result["score"] < min_score:
            continue
        key = tuple(sorted((a["id"], b["id"])))
        if key in seen:
            continue
        seen.add(key)
        candidate = {
            "id": new_id(),
            "case_id": case_id,
            "a": a["id"],
            "b": b["id"],
            "score": result["score"],
            "method": result["method"],
            "features": result["features"],
            "reasons": result["reasons"],
            "status": "needs_review" if result["features"]["homonym_risk"] else "candidate",
            "created": now(),
        }
        out.append(candidate)

    if persist and out:
        def op():
            for c in out:
                db.conn.execute(
                    "INSERT OR IGNORE INTO entity_candidates(id, case_id, a, b, score, method, features, "
                    "status, created, reviewed, reviewer, notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (c["id"], case_id, c["a"], c["b"], c["score"], c["method"], jdump(c["features"]),
                     c["status"], c["created"], None, "", ""),
                )
            log_audit(db.conn, case_id=case_id, actor="system", action="entity_resolution.generated",
                      target=f"case:{case_id}", detail={"candidates": len(out)})

        with db.lock:
            op()
            db._commit()
    return out


def list_candidates(case_id: int, status: str | None = None, limit: int = 100) -> list[dict]:
    with db.lock:
        if status:
            items = rows(db.conn, "SELECT * FROM entity_candidates WHERE case_id=? AND status=? "
                                  "ORDER BY score DESC LIMIT ?", (case_id, status, min(limit, 500)))
        else:
            items = rows(db.conn, "SELECT * FROM entity_candidates WHERE case_id=? "
                                  "ORDER BY score DESC LIMIT ?", (case_id, min(limit, 500)))
    for item in items:
        item["features"] = jload(item.get("features"), {})
        item["a_entity"] = db.get_entity(item["case_id"], item["a"])
        item["b_entity"] = db.get_entity(item["case_id"], item["b"])
        item["explanation"] = _explain(item)
    return items


def _explain(item: dict) -> str:
    feat = item.get("features") or {}
    parts = [
        f"Similitud textual {feat.get('text_similarity', 0):.2f} ({feat.get('text_reason', '')})",
        f"Identificadores fuertes compartidos: {feat.get('strong_identifiers_shared', 0)}",
    ]
    if feat.get("homonym_risk"):
        parts.append("Riesgo de homónimo: requiere revisión humana")
    parts.append("Una coincidencia no confirma identidad")
    return " · ".join(parts)


def review_candidate(case_id: int, candidate_id: str, status: str, *, reviewer: str = "local-analyst",
                     notes: str = "") -> dict:
    if status not in STATUSES:
        raise ValueError("Estado de revisión no válido")
    with db.lock:
        row = db.conn.execute("SELECT * FROM entity_candidates WHERE case_id=? AND id=?",
                              (case_id, candidate_id)).fetchone()
    if not row:
        raise KeyError("Candidato no encontrado")
    item = dict(row)

    def op():
        db.conn.execute(
            "UPDATE entity_candidates SET status=?, reviewed=?, reviewer=?, notes=? WHERE case_id=? AND id=?",
            (status, now(), reviewer[:120], notes[:2000], case_id, candidate_id),
        )
        if status == "confirmed":
            db.add_edge(case_id, item["a"], item["b"], "posible_misma_entidad", "manual")
        log_audit(db.conn, case_id=case_id, actor=reviewer, action=f"entity_resolution.{status}",
                  target=candidate_id, detail={"score": item["score"], "notes": notes})

    with db.lock:
        op()
        db._commit()
    return {"id": candidate_id, "status": status, "reviewer": reviewer, "notes": notes}


def stats(case_id: int) -> dict:
    with db.lock:
        data = rows(db.conn, "SELECT status, COUNT(*) AS n FROM entity_candidates WHERE case_id=? GROUP BY status",
                    (case_id,))
    counts = {s: 0 for s in STATUSES}
    for row in data:
        counts[row["status"]] = row["n"]
    return {"case_id": case_id, "counts": counts, "total": sum(counts.values())}
