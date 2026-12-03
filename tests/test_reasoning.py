"""Tests del motor de razonamiento y sus garantías epistémicas."""

from __future__ import annotations

from app import reasoning


def _case_with_hypothesis_inputs(client, auth, name):
    from tests.utils_v3 import add_edge, add_entity, add_evidence, make_case

    case = make_case(client, auth, name)
    a = add_entity(case["id"], "username", "reason_a")
    b = add_entity(case["id"], "username", "reason_b")
    domain = add_entity(case["id"], "domain", "shared.example")
    add_edge(case["id"], a["id"], domain["id"], "resuelve_a", "test")
    add_edge(case["id"], b["id"], domain["id"], "resuelve_a", "test")
    add_evidence(case["id"], content={"a": 1}, entity_id=a["id"], source="fuente-1")
    add_evidence(case["id"], content={"b": 2}, entity_id=b["id"], source="fuente-2")
    return case, a, b


def test_generate_hypotheses_has_support_contradiction_and_gaps(client, auth):
    case, _, _ = _case_with_hypothesis_inputs(client, auth, "razonamiento")
    result = reasoning.generate_hypotheses(case["id"])
    assert result["generated"] >= 1
    hypotheses = reasoning.list_hypotheses(case["id"])
    assert hypotheses
    hyp = hypotheses[0]
    assert hyp["confidence_kind"] == "heuristic"
    assert isinstance(hyp["missing"], list)
    assert isinstance(hyp["biases"], list)
    assert hyp["explanation"]["caveat"].startswith("La confianza es heurística")
    assert "support" in hyp and "contradict" in hyp


def test_confidence_is_bounded_and_explained():
    result = reasoning._confidence(5, 0, independent_sources=3, temporal_consistency=True, missing=0)
    assert 0 <= result["confidence"] <= 0.85
    assert result["kind"] == "heuristic"
    assert any("No es una probabilidad" in line for line in result["explanation"])


def test_hypothesis_review_requires_human_and_valid_status(client, auth):
    case, _, _ = _case_with_hypothesis_inputs(client, auth, "razonamiento-review")
    reasoning.generate_hypotheses(case["id"])
    hyp = reasoning.list_hypotheses(case["id"])[0]
    reviewed = reasoning.review_hypothesis(case["id"], hyp["id"], "supported", reviewer="humano")
    assert reviewed["status"] == "supported"
    try:
        reasoning.review_hypothesis(case["id"], hyp["id"], "fact", reviewer="humano")
    except ValueError:
        pass
    else:
        raise AssertionError("Estado inválido aceptado")


def test_next_steps_are_lawful_and_referenced(client, auth):
    case, _, _ = _case_with_hypothesis_inputs(client, auth, "razonamiento-steps")
    reasoning.generate_hypotheses(case["id"])
    steps = reasoning.next_steps(case["id"])
    assert steps
    assert any("lícita" in step or "lícito" in step for step in steps)
    assert any("base legítima" in step for step in steps)
