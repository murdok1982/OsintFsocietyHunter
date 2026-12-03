"""Utilidades compartidas por los tests 3.0."""

from __future__ import annotations

from app.db import db
from app.evidence import create_evidence
from app.models import entity_id


def make_case(client, auth, name: str) -> dict:
    response = client.post("/api/cases", json={"name": name}, headers=auth)
    assert response.status_code == 200, response.text
    return response.json()


def add_entity(case_id: int, etype: str, value: str, attrs: dict | None = None) -> dict:
    entity, _ = db.upsert_entity(case_id, etype, value, attrs or {})
    return entity


def add_edge(case_id: int, src: str, dst: str, label: str = "relacionado", source: str = "test") -> None:
    db.add_edge(case_id, src, dst, label, source)


def add_evidence(case_id: int, *, source: str = "test-source", method: str = "test",
                 content=None, entity_id: str | None = None, confidence: float = 0.6) -> dict:
    record, _ = create_evidence(
        case_id,
        source=source,
        method=method,
        content=content or {"note": "evidencia sintética de prueba"},
        entity_id=entity_id,
        confidence=confidence,
    )
    return record


def eid(etype: str, value: str) -> str:
    return entity_id(etype, value)
