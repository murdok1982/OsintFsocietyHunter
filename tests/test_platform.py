import re


def test_health_and_meta(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    data = health.json()
    assert data["status"] == "ok"
    assert data["schema"] >= 3
    assert data["fts"] is True
    assert data["tables"]["cases"] >= 0

    meta = client.get("/api/meta")
    assert meta.status_code == 200
    assert "username" in meta.json()["entity_types"]
    assert meta.json()["platform"]["name"].startswith("OsintFsocietyHunter")
    assert "DISCOVER" in meta.json()["platform"]["motto"]


def test_migrations_create_platform_tables(client):
    from app.db import CURRENT_SCHEMA_VERSION, db

    with db.lock:
        names = {row[0] for row in db.conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
    for table in ("cases", "entities", "edges", "runs", "evidence", "evidence_fts", "jobs", "job_events"):
        assert table in names
    assert db.schema_version() == CURRENT_SCHEMA_VERSION


def test_case_entity_graph_roundtrip(client, auth, case):
    entity = client.post(
        f"/api/cases/{case['id']}/entities",
        json={"value": "analista@example.org", "type": "email"},
        headers=auth,
    )
    assert entity.status_code == 200
    data = client.get(f"/api/cases/{case['id']}")
    assert data.status_code == 200
    payload = data.json()
    assert any(e["value"] == "analista@example.org" for e in payload["entities"])
    assert payload["case"]["id"] == case["id"]


def test_csrf_rejected_without_token(client, case):
    response = client.post(f"/api/cases/{case['id']}/entities", json={"value": "sin-token", "type": "username"})
    assert response.status_code == 403
    assert "request_id" in response.json()


def test_adapters_catalog(client):
    response = client.get("/api/adapters")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 40
    required = {"name", "title", "category", "capabilities", "keys", "rate_limit", "state", "breaker", "ready"}
    for adapter in data["adapters"][:10]:
        assert required <= set(adapter)
        assert isinstance(adapter["capabilities"], list)
    assert "identity" in data["categories"]


def test_dashboard_real_data(client, auth, case):
    client.post(f"/api/cases/{case['id']}/entities", json={"value": "dashuser", "type": "username"}, headers=auth)
    response = client.get(f"/api/cases/{case['id']}/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert data["counts"]["entities"] >= 1
    assert data["counts"]["evidence"] >= 1
    assert data["health"]["schema"] >= 3
    assert isinstance(data["activity"], list)


def test_backup_and_maintenance(client, auth):
    backup = client.post("/api/system/backup", json={"name": "prueba"}, headers=auth)
    assert backup.status_code == 200
    assert backup.json()["bytes"] > 0
    maintenance = client.post("/api/system/maintenance", headers=auth)
    assert maintenance.status_code == 200
    metrics = client.get("/api/system/metrics")
    assert metrics.status_code == 200
    assert "circuit_breakers" in metrics.json()
