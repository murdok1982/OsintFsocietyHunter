"""Tests del registro de fuentes y fiabilidad explicable."""

from __future__ import annotations

from app.source_registry import (
    adapter_state,
    catalog,
    coverage_report,
    independence_groups,
    record_run,
    reliability,
    reliability_score,
    save_reliability,
)


def test_catalog_has_all_adapters_with_real_states():
    items = catalog()
    assert len(items) == 49
    names = {item["id"] for item in items}
    assert "dns_records" in names
    for item in items:
        assert item["state"] in {
            "AVAILABLE", "DEGRADED", "RATE_LIMITED", "BLOCKED", "DISABLED",
            "NOT_CONFIGURED", "UNAVAILABLE", "ERROR", "NOT_CHECKED",
        }
        assert "declares" in item


def test_state_not_checked_without_runs():
    item = next(i for i in catalog() if i["id"] == "dns_records")
    assert item["state"] in {"NOT_CHECKED", "AVAILABLE", "DEGRADED", "ERROR"}


def test_record_run_changes_state_to_available():
    for _ in range(3):
        record_run("test_source_available", status="ok", items=2)
    item = adapter_state("test_source_available", {"keys": [], "status": "active", "requires_network": True})
    assert item["state"] == "AVAILABLE"
    assert item["success_rate"] == 1.0


def test_failures_degrade_then_error():
    for i in range(4):
        record_run("test_source_flaky", status="ok" if i == 0 else "error")
    item = adapter_state("test_source_flaky", {"keys": [], "status": "active", "requires_network": True})
    assert item["state"] == "ERROR"
    assert item["error_rate"] > 0.5


def test_rate_limited_state():
    record_run("test_source_rate", status="rate_limited")
    item = adapter_state("test_source_rate", {"keys": [], "status": "active", "requires_network": True})
    assert item["state"] == "RATE_LIMITED"


def test_reliability_score_explained_not_popularity():
    result = reliability_score({"independence": 0.8, "freshness": 0.6, "coverage": 0.5,
                                "reproducibility": 0.9, "bias": 0.7}, availability=0.95)
    assert 0 <= result["score"] <= 1
    assert result["confidence"] == 1.0
    assert any("peso" in line for line in result["explanation"])
    assert "popularity" not in " ".join(result["explanation"]).lower()


def test_reliability_score_without_data_is_neutral():
    result = reliability_score({})
    assert result["score"] == 0.5
    assert result["confidence"] == 0.0


def test_save_and_read_reliability():
    saved = save_reliability("fuente-x", {"independence": 0.7, "freshness": 0.5, "coverage": 0.4,
                                          "reproducibility": 0.8, "bias": 0.6, "availability": 0.9},
                             sample_size=12, rationale="Evaluación de prueba")
    assert saved["score"] > 0
    read = reliability("fuente-x")
    assert read["status"] == "evaluated"
    assert read["source"] == "fuente-x"


def test_independence_groups_group_same_root_domain():
    groups = independence_groups(["https://www.example.com/a", "https://example.com/b", "https://otro.org"])
    assert len(groups) == 2


def test_coverage_report():
    from app.db import db

    case = db.create_case("cobertura-test")
    record_run("dns_records", case_id=case["id"], status="ok")
    report = coverage_report(case["id"], ["dns_records", "rdap"])
    assert report["completed"] == 1
    assert 0 < report["coverage"] < 1
    assert "rdap" in report["not_run"]
