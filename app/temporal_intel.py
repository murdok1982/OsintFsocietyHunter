"""Motor 04 — Inteligencia temporal.

Separa explícitamente:
- `event_time`   cuándo ocurrió el hecho
- `published_at` cuándo se publicó la fuente
- `observed_at`  cuándo lo observó la plataforma
- `collected_at` cuándo se guardó la evidencia
- `first_seen` / `last_seen` extremos de observación
- `valid_from` / `valid_until` vigencia de la relación

Las fechas estimadas se marcan como tales; no se convierten en certezas.
"""

from __future__ import annotations

import time
from typing import Any, Iterable

from .db import db
from .intel_store import jdump, jload, log_audit, new_id, now, rows

DATE_FIELDS = ("event_time", "published_at", "observed_at", "collected_at", "first_seen", "last_seen",
               "valid_from", "valid_until")
RELATION_STATUSES = {"observed", "inferred", "hypothesis", "verified", "expired", "disputed"}


def _f(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number > 1e12:  # epoch en milisegundos
        number /= 1000.0
    return number if number > 0 else None


def add_relation(
    case_id: int,
    *,
    src: str,
    dst: str,
    rel: str,
    valid_from: Any = None,
    valid_until: Any = None,
    event_time: Any = None,
    published_at: Any = None,
    observed_at: Any = None,
    first_seen: Any = None,
    last_seen: Any = None,
    confidence: float = 0.5,
    evidence_ids: Iterable[str] | None = None,
    status: str = "observed",
    notes: str = "",
) -> dict:
    if status not in RELATION_STATUSES:
        raise ValueError("Estado temporal no válido")
    record = {
        "id": new_id(),
        "case_id": case_id,
        "src": src,
        "dst": dst,
        "rel": rel[:120],
        "valid_from": _f(valid_from),
        "valid_until": _f(valid_until),
        "event_time": _f(event_time),
        "published_at": _f(published_at),
        "observed_at": _f(observed_at) or now(),
        "first_seen": _f(first_seen) or now(),
        "last_seen": _f(last_seen) or now(),
        "confidence": max(0.0, min(1.0, float(confidence))),
        "evidence_ids": list(dict.fromkeys(evidence_ids or [])),
        "status": status,
        "notes": notes[:2000],
    }

    def op():
        db.conn.execute(
            "INSERT INTO temporal_relations(id, case_id, src, dst, rel, valid_from, valid_until, event_time, "
            "published_at, observed_at, first_seen, last_seen, confidence, evidence_ids, status, notes) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (record["id"], case_id, src, dst, record["rel"], record["valid_from"], record["valid_until"],
             record["event_time"], record["published_at"], record["observed_at"], record["first_seen"],
             record["last_seen"], record["confidence"], jdump(record["evidence_ids"]), record["status"],
             record["notes"]),
        )
        log_audit(db.conn, case_id=case_id, actor="system", action="temporal.relation.added",
                  target=f"{src}->{dst}:{rel}", detail={"status": status, "confidence": record["confidence"]})

    with db.lock:
        op()
        db._commit()
    return record


def list_relations(case_id: int, *, src: str | None = None, active_at: float | None = None,
                   limit: int = 200) -> list[dict]:
    sql = "SELECT * FROM temporal_relations WHERE case_id=?"
    params: list[Any] = [case_id]
    if src:
        sql += " AND src=?"
        params.append(src)
    if active_at is not None:
        sql += " AND (valid_from IS NULL OR valid_from<=?) AND (valid_until IS NULL OR valid_until>=?)"
        params.extend([active_at, active_at])
    sql += " ORDER BY COALESCE(first_seen, observed_at) DESC LIMIT ?"
    params.append(min(limit, 1000))
    with db.lock:
        items = rows(db.conn, sql, params)
    for item in items:
        item["evidence_ids"] = jload(item.get("evidence_ids"), [])
    return items


def contradictions(case_id: int) -> list[dict]:
    found: list[dict] = []
    for rel in list_relations(case_id, limit=1000):
        if rel.get("valid_from") and rel.get("valid_until") and rel["valid_from"] > rel["valid_until"]:
            found.append({
                "type": "validity_inverted",
                "relation_id": rel["id"],
                "detail": "valid_from posterior a valid_until",
                "severity": "high",
            })
        if rel.get("published_at") and rel.get("event_time") and rel["published_at"] + 60 < rel["event_time"]:
            found.append({
                "type": "publication_before_event",
                "relation_id": rel["id"],
                "detail": "La fuente se publicó antes del evento que describe",
                "severity": "medium",
            })
        if rel.get("first_seen") and rel.get("last_seen") and rel["first_seen"] > rel["last_seen"]:
            found.append({
                "type": "seen_range_inverted",
                "relation_id": rel["id"],
                "detail": "first_seen posterior a last_seen",
                "severity": "medium",
            })
        if rel.get("event_time") and rel.get("observed_at") and rel["event_time"] > rel["observed_at"] + 86400:
            found.append({
                "type": "future_event",
                "relation_id": rel["id"],
                "detail": "event_time está en el futuro respecto a la observación (posible fecha estimada)",
                "severity": "low",
            })
    return found


def timeline(case_id: int, *, entity_ids: Iterable[str] | None = None) -> dict:
    wanted = set(entity_ids or [])
    events: list[dict] = []

    with db.lock:
        rels = rows(db.conn, "SELECT * FROM temporal_relations WHERE case_id=? ORDER BY COALESCE(first_seen, observed_at)",
                    (case_id,))
        evs = rows(db.conn, "SELECT id, entity_id, source, published_at, collected_at, sha256, notes "
                            "FROM evidence WHERE case_id=? ORDER BY collected_at", (case_id,))
    for rel in rels:
        if wanted and rel["src"] not in wanted and rel["dst"] not in wanted:
            continue
        events.append({
            "kind": "relation",
            "id": rel["id"],
            "at": rel.get("event_time") or rel.get("first_seen") or rel.get("observed_at"),
            "date_kind": "event" if rel.get("event_time") else "first_seen",
            "label": f"{rel['src']} → {rel['dst']} ({rel['rel']})",
            "status": rel.get("status"),
            "confidence": rel.get("confidence"),
            "source": "temporal_relations",
        })
    for ev in evs:
        if wanted and ev.get("entity_id") not in wanted:
            continue
        events.append({
            "kind": "evidence",
            "id": ev["id"],
            "at": ev.get("published_at") or ev.get("collected_at"),
            "date_kind": "published" if ev.get("published_at") else "collected",
            "label": f"Evidencia: {ev['source']}",
            "status": "collected",
            "confidence": None,
            "source": ev["source"],
        })
    events.sort(key=lambda e: e["at"] or 0)
    return {
        "case_id": case_id,
        "events": events,
        "count": len(events),
        "estimated_dates": [e["id"] for e in events if e["date_kind"] in ("first_seen",)],
        "contradictions": contradictions(case_id),
    }


def _graph_payload(case_id: int) -> dict:
    graph = db.graph(case_id)
    return {
        "entities": [
            {"id": e["id"], "type": e["type"], "value": e["value"], "created": e.get("created")}
            for e in graph["entities"]
        ],
        "edges": [
            {"src": e["src"], "dst": e["dst"], "label": e["label"]} for e in graph["edges"]
        ],
    }


def capture_snapshot(case_id: int) -> dict:
    import hashlib
    import json

    payload = _graph_payload(case_id)
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    root = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    record = {
        "id": new_id(),
        "case_id": case_id,
        "created": now(),
        "nodes": len(payload["entities"]),
        "edges": len(payload["edges"]),
        "payload": canonical,
        "root_hash": root,
    }

    def op():
        db.conn.execute(
            "INSERT INTO graph_snapshots(id, case_id, created, nodes, edges, payload, root_hash) "
            "VALUES(?,?,?,?,?,?,?)",
            (record["id"], case_id, record["created"], record["nodes"], record["edges"],
             record["payload"], record["root_hash"]),
        )

    with db.lock:
        op()
        db._commit()
    return record


def snapshots(case_id: int, limit: int = 20) -> list[dict]:
    with db.lock:
        return rows(db.conn, "SELECT id, case_id, created, nodes, edges, root_hash FROM graph_snapshots "
                             "WHERE case_id=? ORDER BY created DESC LIMIT ?", (case_id, min(limit, 200)))


def diff_snapshots(case_id: int, older_id: str, newer_id: str) -> dict:
    with db.lock:
        a = db.conn.execute("SELECT * FROM graph_snapshots WHERE case_id=? AND id=?", (case_id, older_id)).fetchone()
        b = db.conn.execute("SELECT * FROM graph_snapshots WHERE case_id=? AND id=?", (case_id, newer_id)).fetchone()
    if not a or not b:
        raise KeyError("Snapshot no encontrado")
    first = jload(a["payload"], {})
    second = jload(b["payload"], {})
    old_nodes = {e["id"]: e for e in first.get("entities", [])}
    new_nodes = {e["id"]: e for e in second.get("entities", [])}
    old_edges = {(e["src"], e["dst"], e["label"]) for e in first.get("edges", [])}
    new_edges = {(e["src"], e["dst"], e["label"]) for e in second.get("edges", [])}
    return {
        "older": {"id": older_id, "created": a["created"], "root_hash": a["root_hash"]},
        "newer": {"id": newer_id, "created": b["created"], "root_hash": b["root_hash"]},
        "entities_added": sorted(set(new_nodes) - set(old_nodes)),
        "entities_removed": sorted(set(old_nodes) - set(new_nodes)),
        "edges_added": sorted(new_edges - old_edges),
        "edges_removed": sorted(old_edges - new_edges),
        "counts": {
            "entities_delta": len(new_nodes) - len(old_nodes),
            "edges_delta": len(new_edges) - len(old_edges),
        },
    }


def replay(case_id: int, at: float, *, include_estimated: bool = False) -> dict:
    """Reconstruye el grafo tal como se conocía en `at`."""
    entities = {e["id"]: e for e in _graph_payload(case_id)["entities"] if e.get("created") and e["created"] <= at}
    relations = []
    for rel in list_relations(case_id, limit=1000):
        start = rel.get("first_seen") or rel.get("observed_at") or 0
        end = rel.get("valid_until")
        if start > at:
            continue
        if end is not None and end < at:
            continue
        if rel.get("status") == "hypothesis" and not include_estimated:
            continue
        if rel["src"] in entities and rel["dst"] in entities:
            relations.append(rel)
    return {
        "case_id": case_id,
        "at": at,
        "entities": list(entities.values()),
        "relations": relations,
        "counts": {"entities": len(entities), "relations": len(relations)},
        "note": "Reconstrucción basada en first_seen/valid_from persistidos; no prueba que el hecho existiera antes de su observación",
    }
