"""Tests de resolución de entidades: normalización, homónimos y revisión humana."""

from __future__ import annotations

from app.db import db
from app.entity_resolution import (
    alias_variants,
    generate_candidates,
    list_candidates,
    normalize_text,
    review_candidate,
    score_candidate,
    stats,
)


def test_normalize_unicode_and_accents():
    assert normalize_text("  Álex   PÉREZ ") == "alex perez"
    assert normalize_text("Ａｌｅｘ") == "alex"


def test_alias_variants():
    variants = alias_variants("Alex_Perez")
    assert "alexp" in variants or "alex.perez" in variants
    assert all(len(v) >= 3 for v in variants)


def test_identical_aliases_are_not_confirmed():
    a = {"id": "username:alex", "type": "username", "value": "alex", "attrs": {"Ciudad": "Santiago"}}
    b = {"id": "username:alex2", "type": "username", "value": "ALEX", "attrs": {"Ciudad": "Lima"}}
    result = score_candidate(a, b)
    assert result["eligible"]
    assert result["score"] >= 0.62
    assert result["features"]["homonym_risk"] is True
    assert result["score"] < 0.95


def test_shared_strong_identifier_increases_score():
    weak = score_candidate(
        {"id": "a", "type": "username", "value": "alex", "attrs": {}},
        {"id": "b", "type": "username", "value": "alex_", "attrs": {}},
    )
    strong = score_candidate(
        {"id": "c", "type": "email", "value": "alex@example.com", "attrs": {"Teléfono": "+56911111111"}},
        {"id": "d", "type": "email", "value": "alex@example.com", "attrs": {"Teléfono": "+56911111111"}},
    )
    assert strong["score"] >= weak["score"]


def test_generate_and_review_candidates(client, auth):
    from tests.utils_v3 import add_entity, make_case

    case = make_case(client, auth, "resolucion")
    add_entity(case["id"], "username", "alex.perez", {"Ciudad": "Santiago"})
    add_entity(case["id"], "username", "alexperez", {"Ciudad": "Santiago"})
    add_entity(case["id"], "username", "otro_totalmente", {"Ciudad": "Quito"})
    generated = generate_candidates(case["id"], min_score=0.5)
    assert generated
    items = list_candidates(case["id"])
    assert items
    candidate = items[0]
    assert candidate["status"] in {"candidate", "needs_review"}
    reviewed = review_candidate(case["id"], candidate["id"], "confirmed", reviewer="analista")
    assert reviewed["status"] == "confirmed"
    assert stats(case["id"])["counts"]["confirmed"] >= 1


def test_review_rejects_invalid_status(client, auth):
    from tests.utils_v3 import add_entity, make_case

    case = make_case(client, auth, "resolucion2")
    add_entity(case["id"], "username", "foo.bar", {})
    add_entity(case["id"], "username", "foobar", {})
    generate_candidates(case["id"], min_score=0.5)
    items = list_candidates(case["id"])
    if not items:
        return
    try:
        review_candidate(case["id"], items[0]["id"], "auto_confirmed")
    except ValueError:
        return
    raise AssertionError("Estado inválido aceptado")
