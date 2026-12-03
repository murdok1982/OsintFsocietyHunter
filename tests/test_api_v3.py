"""Tests de contrato de la API 3.0, CSRF y errores controlados."""

from __future__ import annotations


def test_health_v3(client):
    response = client.get("/api/v3/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["schema_version"] >= 4
    assert data["engines"] == 18


def test_sources_catalog_and_reliability(client, auth):
    catalog = client.get("/api/v3/sources")
    assert catalog.status_code == 200
    assert catalog.json()["total"] == 49
    response = client.post("/api/v3/sources/reliability", json={
        "source": "api-v3-source",
        "independence": 0.7,
        "freshness": 0.6,
        "coverage": 0.5,
        "reproducibility": 0.8,
        "bias": 0.6,
        "availability": 0.9,
        "sample_size": 10,
        "rationale": "Evaluación de contrato",
    }, headers=auth)
    assert response.status_code == 200, response.text
    assert response.json()["score"] > 0
    read = client.get("/api/v3/sources/api-v3-source/reliability")
    assert read.status_code == 200
    assert read.json()["status"] == "evaluated"


def test_mutations_require_csrf(client):
    response = client.post("/api/v3/sources/reliability", json={"source": "x"})
    assert response.status_code == 403


def test_case_endpoints_roundtrip(client, auth):
    from tests.utils_v3 import add_edge, add_entity, add_evidence, make_case

    case = make_case(client, auth, "api-v3")
    a = add_entity(case["id"], "username", "api_a")
    b = add_entity(case["id"], "username", "api_b")
    add_edge(case["id"], a["id"], b["id"], "relacionado", "test")
    add_evidence(case["id"], entity_id=a["id"], content={"x": 1})

    assert client.get(f"/api/v3/cases/{case['id']}/entity-candidates").status_code == 200
    assert client.post(f"/api/v3/cases/{case['id']}/entity-candidates/generate",
                       headers=auth).status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/temporal").status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/graph").status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/geoint").status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/cti").status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/documents").status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/hypotheses").status_code == 200
    assert client.post(f"/api/v3/cases/{case['id']}/hypotheses/generate",
                       headers=auth).status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/rag/stats").status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/privacy").status_code == 200
    assert client.get(f"/api/v3/cases/{case['id']}/custody/checkpoints").status_code == 200


def test_custody_and_cti_endpoints(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "api-v3-custody")
    add_evidence(case["id"], content={"x": 1})
    assert client.post(f"/api/v3/cases/{case['id']}/custody/checkpoints",
                       headers=auth).status_code == 200
    verify = client.get(f"/api/v3/cases/{case['id']}/custody/verify")
    assert verify.status_code == 200
    assert verify.json()["signature_ok"] is True
    package = client.get(f"/api/v3/cases/{case['id']}/custody/package")
    assert package.status_code == 200
    assert package.json()["private_key_included"] is False

    indicator = client.post(f"/api/v3/cases/{case['id']}/cti/indicators", json={
        "value": "indicator.example", "tlp": "AMBER", "confidence": 0.6, "labels": ["phishing"],
    }, headers=auth)
    assert indicator.status_code == 200, indicator.text
    stix = client.get(f"/api/v3/cases/{case['id']}/cti/stix")
    assert stix.status_code == 200
    assert stix.json()["type"] == "bundle"
    misp = client.get(f"/api/v3/cases/{case['id']}/cti/misp")
    assert misp.status_code == 200


def test_agent_endpoint_deterministic(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "api-v3-agent")
    response = client.post(f"/api/v3/cases/{case['id']}/agents/director/run",
                           json={"question": "estado"}, headers=auth)
    assert response.status_code == 200, response.text
    assert response.json()["status"] in {"ok_deterministic", "ok"}
    run_id = response.json()["run_id"]
    detail = client.get(f"/api/v3/cases/{case['id']}/agents/runs/{run_id}")
    assert detail.status_code == 200


def test_rag_search_endpoint(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "api-v3-rag")
    add_evidence(case["id"], content={"texto": "infraestructura compartida del dominio"})
    assert client.post(f"/api/v3/cases/{case['id']}/rag/index",
                       headers=auth).status_code == 200
    response = client.post(f"/api/v3/cases/{case['id']}/rag/search",
                           json={"query": "infraestructura", "limit": 5}, headers=auth)
    assert response.status_code == 200
    assert response.json()["results"]


def test_privacy_endpoint(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "api-v3-privacy")
    response = client.put(f"/api/v3/cases/{case['id']}/privacy", json={
        "purpose": "Prueba", "legal_basis": "Base", "retention_days": 30, "sensitivity": "standard",
    }, headers=auth)
    assert response.status_code == 200
    assert response.json()["purpose"] == "Prueba"


def test_network_endpoint_requires_explicit_flag(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "api-v3-net")
    response = client.post(f"/api/v3/cases/{case['id']}/infra/dns",
                           json={"target": "example.com", "allow_network": False}, headers=auth)
    assert response.status_code == 400
    assert "allow_network" in response.json()["detail"]


def test_report3_json(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "api-v3-report")
    response = client.get(f"/api/v3/cases/{case['id']}/report3?format=json")
    assert response.status_code == 200
    assert response.json()["sections"]


def test_unknown_case_returns_404(client):
    assert client.get("/api/v3/cases/999999/graph").status_code == 404
    assert client.get("/api/v3/cases/999999/temporal").status_code == 404
