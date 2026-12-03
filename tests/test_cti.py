"""Tests CTI: normalización, STIX 2.1, TLP y ciclo de vida."""

from __future__ import annotations

import time

from app import cti


def test_normalize_iocs():
    assert cti.normalize_ioc("8.8.8.8")["type"] == "ipv4-addr"
    assert cti.normalize_ioc("example.com")["type"] == "domain-name"
    assert cti.normalize_ioc("https://example.com/x")["type"] == "url"
    assert cti.normalize_ioc("user@example.com")["type"] == "email-addr"
    digest = "a" * 64
    assert cti.normalize_ioc(digest)["type"] == "file"


def test_invalid_ioc_rejected():
    for value in ("not an ioc", "999.999.999.999", "http://", "zzzz"):
        try:
            cti.normalize_ioc(value)
        except ValueError:
            continue
        raise AssertionError(f"IOC inválido aceptado: {value}")


def test_upsert_and_lifecycle(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "cti")
    cti.upsert_indicator(case["id"], "malicious.example", tlp="RED", confidence=0.8,
                         labels=["c2"], sources=["test"])
    cti.upsert_indicator(case["id"], "1.2.3.4", valid_until=time.time() - 10)
    items = cti.list_indicators(case["id"])
    assert any(i["lifecycle"] == "active" for i in items)
    assert any(i["lifecycle"] == "expired" for i in items)
    summary = cti.summary(case["id"])
    assert summary["total"] >= 2
    assert summary["misp"]["status"] == "NOT_CONFIGURED"


def test_stix_roundtrip(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "cti-stix")
    cti.upsert_indicator(case["id"], "evil.example", tlp="AMBER", confidence=0.7,
                         labels=["phishing"], sources=["unit"])
    bundle = cti.to_stix(case["id"])
    assert bundle["type"] == "bundle"
    assert bundle["spec_version"] == "2.1"
    indicator = bundle["objects"][0]
    assert indicator["pattern"].startswith("[domain-name:value =")
    assert indicator["object_marking_refs"]

    other = make_case(client, auth, "cti-stix-import")
    result = cti.from_stix(bundle, other["id"])
    assert result["imported"] == 1
    imported = cti.list_indicators(other["id"])
    assert imported[0]["value"] == "evil.example"
    assert imported[0]["tlp"] == "AMBER"


def test_stix_rejects_invalid_bundle(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "cti-invalid")
    for payload in ({"type": "indicator"}, {"type": "bundle", "spec_version": "2.0"}):
        try:
            cti.from_stix(payload, case["id"])
        except ValueError:
            continue
        raise AssertionError("Bundle inválido aceptado")


def test_misp_payload_and_mitre():
    mapping = cti.mitre_mapping(["phishing", "c2"])
    assert {m["technique"] for m in mapping} == {"T1566", "T1071"}
    payload = cti.misp_payload(1)
    assert "Event" in payload


def test_invalid_tlp(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "cti-tlp")
    try:
        cti.upsert_indicator(case["id"], "x.example", tlp="PURPLE")
    except ValueError:
        return
    raise AssertionError("TLP inválido aceptado")
