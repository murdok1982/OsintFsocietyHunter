"""Tests del laboratorio de evaluación científica."""

from __future__ import annotations

from app import evaluation


def test_binary_metrics_known_values():
    pairs = [(0.9, 1), (0.8, 1), (0.2, 0), (0.4, 0)]
    metrics = evaluation.binary_metrics(pairs, threshold=0.5)
    assert metrics["tp"] == 2
    assert metrics["tn"] == 2
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0
    assert metrics["brier_score"] is not None


def test_false_positive_rate():
    pairs = [(0.9, 0), (0.8, 0), (0.2, 0), (0.1, 1)]
    metrics = evaluation.binary_metrics(pairs, threshold=0.5)
    assert metrics["fp"] == 2
    assert metrics["fn"] == 1
    assert metrics["false_positive_rate"] == 0.6667


def test_calibration_ece():
    pairs = [(1.0, 1)] * 10 + [(0.0, 0)] * 10
    result = evaluation.calibration(pairs)
    assert result["ece"] == 0.0
    assert result["n"] == 20


def test_entity_resolution_synthetic_has_labels_and_metrics():
    result = evaluation.evaluate_entity_resolution()
    assert result["dataset"]["n"] > 100
    assert 0 <= result["metrics"]["precision"] <= 1
    assert result["metrics"]["calibration_ece"] is not None
    assert any("sintético" in x.lower() for x in result["limitations"])


def test_graph_benchmark_small_passes():
    result = evaluation.graph_benchmark(nodes=120, edges=240)
    assert result["nodes"] == 120
    assert result["pagerank_nodes"] == 120
    assert result["budget_seconds"] == 15


def test_run_all_persists(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "evaluacion")
    add_evidence(case["id"], content={"x": 1})
    run = evaluation.run_all(case["id"])
    assert run["metrics"]["entity_resolution"]["metrics"]["n"] > 0
    assert run["metrics"]["report_consistency"]["consistent"] is True
    history = evaluation.history()
    assert any(item["id"] == run["id"] for item in history)


def test_citation_accuracy(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "evaluacion-citas")
    ev = add_evidence(case["id"], content={"x": 1})
    result = evaluation.evaluate_citation_accuracy(case["id"], [ev["id"], "fake"])
    assert result["citation_accuracy"] == 0.5
    assert result["invalid"] == ["fake"]
