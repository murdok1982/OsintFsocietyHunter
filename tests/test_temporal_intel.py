"""Tests de inteligencia temporal: vigencia, contradicciones, snapshots y replay."""

from __future__ import annotations

import time

from app import temporal_intel
from app.db import db


def _case(client, auth, name):
    from tests.utils_v3 import make_case

    return make_case(client, auth, name)


def test_relation_keeps_date_kinds(client, auth):
    case = _case(client, auth, "temporal-fechas")
    now = time.time()
    rel = temporal_intel.add_relation(
        case["id"], src="username:a", dst="username:b", rel="alias",
        event_time=now - 500, published_at=now - 400, observed_at=now,
        valid_from=now - 300, valid_until=now + 300, confidence=0.4,
    )
    assert rel["event_time"] < rel["published_at"] < rel["observed_at"]
    assert rel["status"] == "observed"
    items = temporal_intel.list_relations(case["id"])
    assert items and items[0]["evidence_ids"] == []


def test_contradictions_detected(client, auth):
    case = _case(client, auth, "temporal-contradicciones")
    now = time.time()
    temporal_intel.add_relation(case["id"], src="a", dst="b", rel="x",
                                valid_from=now, valid_until=now - 100)
    found = temporal_intel.contradictions(case["id"])
    assert any(item["type"] == "validity_inverted" for item in found)


def test_snapshot_diff_and_replay(client, auth):
    from tests.utils_v3 import add_edge, add_entity

    case = _case(client, auth, "temporal-snapshot")
    a = add_entity(case["id"], "username", "replay_a")
    b = add_entity(case["id"], "username", "replay_b")
    add_edge(case["id"], a["id"], b["id"], "relacionado", "test")
    first = temporal_intel.capture_snapshot(case["id"])
    c = add_entity(case["id"], "domain", "replay.example")
    add_edge(case["id"], a["id"], c["id"], "resuelve_a", "test")
    second = temporal_intel.capture_snapshot(case["id"])
    diff = temporal_intel.diff_snapshots(case["id"], first["id"], second["id"])
    assert c["id"] in diff["entities_added"]
    assert diff["counts"]["entities_delta"] == 1

    replay = temporal_intel.replay(case["id"], time.time() + 5)
    assert replay["counts"]["entities"] >= 2
    assert "note" in replay


def test_timeline_separates_evidence_dates(client, auth):
    from tests.utils_v3 import add_entity, add_evidence

    case = _case(client, auth, "temporal-timeline")
    ent = add_entity(case["id"], "username", "timeline_user")
    add_evidence(case["id"], content={"x": 1}, entity_id=ent["id"])
    timeline = temporal_intel.timeline(case["id"])
    assert timeline["count"] >= 1
    assert "estimated_dates" in timeline
    assert timeline["contradictions"] == []


def test_invalid_status_rejected(client, auth):
    case = _case(client, auth, "temporal-status")
    try:
        temporal_intel.add_relation(case["id"], src="a", dst="b", rel="x", status="certain")
    except ValueError:
        return
    raise AssertionError("Estado temporal inválido aceptado")
