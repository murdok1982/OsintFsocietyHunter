"""Tests de Graph Intelligence."""

from __future__ import annotations

from app import graph_intel


def _build_case(client, auth, name):
    from tests.utils_v3 import add_edge, add_entity, make_case

    case = make_case(client, auth, name)
    identities = [add_entity(case["id"], "username", f"graph_user_{i}") for i in range(6)]
    domain = add_entity(case["id"], "domain", "graph.example")
    org = add_entity(case["id"], "organization", "Graph Org")
    for identity in identities[:3]:
        add_edge(case["id"], identity["id"], domain["id"], "resuelve_a", "test")
        add_edge(case["id"], identity["id"], org["id"], "pertenece_a", "manual")
    add_edge(case["id"], identities[0]["id"], identities[1]["id"], "relacionado", "test")
    add_edge(case["id"], identities[1]["id"], identities[2]["id"], "posible_misma_entidad", "test")
    return case, identities, domain


def test_analyze_returns_explainable_structure(client, auth):
    case, identities, domain = _build_case(client, auth, "grafo")
    result = graph_intel.analyze(case["id"])
    assert result["counts"]["entities"] >= 8
    assert result["communities"]
    assert result["pagerank"]
    assert result["edges"]
    for edge in result["edges"]:
        assert 0 <= edge["confidence"] <= 1
        assert edge["explanation"]
    assert "warning" in result["weak_relationships"]
    assert result["note"].startswith("Las comunidades")


def test_shortest_path(client, auth):
    case, identities, _ = _build_case(client, auth, "grafo-path")
    result = graph_intel.shortest_path(case["id"], identities[0]["id"], identities[2]["id"])
    assert result["found"]
    assert result["path"][0] == identities[0]["id"]
    assert result["path"][-1] == identities[2]["id"]


def test_shared_infrastructure_does_not_confirm_identity(client, auth):
    case, _, _ = _build_case(client, auth, "grafo-infra")
    items = graph_intel.shared_infrastructure(case["id"])
    assert items
    assert "no implica la misma persona" in items[0]["note"]
    assert items[0]["confidence"] < 0.9


def test_unknown_path_raises(client, auth):
    case, _, _ = _build_case(client, auth, "grafo-missing")
    try:
        graph_intel.shortest_path(case["id"], "nope:x", "nope:y")
    except KeyError:
        return
    raise AssertionError("Ruta inexistente aceptada")


def test_temporal_graph_uses_validity(client, auth):
    from tests.utils_v3 import add_entity
    from app import temporal_intel

    case, _, _ = _build_case(client, auth, "grafo-temporal")
    a = add_entity(case["id"], "username", "tg_a")
    b = add_entity(case["id"], "username", "tg_b")
    temporal_intel.add_relation(case["id"], src=a["id"], dst=b["id"], rel="alias",
                                valid_from=1, valid_until=2)
    result = graph_intel.temporal_graph(case["id"], at=1.5)
    assert result["counts"]["edges"] == 1
    result_later = graph_intel.temporal_graph(case["id"], at=10)
    assert result_later["counts"]["edges"] == 0


def test_aggregate_score_is_labelled_heuristic(client, auth):
    case, _, _ = _build_case(client, auth, "grafo-score")
    result = graph_intel.analyze(case["id"])
    score = graph_intel.aggregate_score(result)
    assert score["kind"] == "structural_heuristic"
    assert any("No es una probabilidad" in line for line in score["explanation"])
