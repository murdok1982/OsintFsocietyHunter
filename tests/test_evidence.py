from app.db import db


def test_evidence_created_from_finding(client, auth, case):
    entity = client.post(
        f"/api/cases/{case['id']}/entities",
        json={"value": "evidenciauser", "type": "username"},
        headers=auth,
    ).json()
    evidence = client.get(f"/api/cases/{case['id']}/evidence").json()["evidence"]
    assert any(e["entity_id"] == entity["id"] for e in evidence)
    item = next(e for e in evidence if e["entity_id"] == entity["id"])
    assert item["sha256"]
    assert item["content"]
    assert item["verification"] == "unverified"


def test_evidence_integrity_and_tamper(client, auth, case):
    response = client.post(
        f"/api/cases/{case['id']}/evidence",
        json={"source": "Prueba", "method": "manual", "content": {"dato": "original"}, "confidence": 0.8},
        headers=auth,
    )
    assert response.status_code == 201
    evidence_id = response.json()["evidence"]["id"]
    ok = client.post(f"/api/evidence/{evidence_id}/verify", headers=auth)
    assert ok.status_code == 200
    assert ok.json()["ok"] is True

    with db.lock:
        db.conn.execute("UPDATE evidence SET content=? WHERE id=?", ('{"dato":"alterado"}', evidence_id))
        db.conn.commit()
    bad = client.post(f"/api/evidence/{evidence_id}/verify", headers=auth)
    assert bad.status_code == 200
    assert bad.json()["ok"] is False
    assert bad.json()["verification"] == "disputed"


def test_evidence_dedup_and_fts(client, auth, case):
    payload = {
        "source": "Fuente única",
        "method": "manual",
        "content": {"hallazgo": "aguja-needle-2026"},
        "confidence": 0.4,
    }
    first = client.post(f"/api/cases/{case['id']}/evidence", json=payload, headers=auth).json()
    second = client.post(f"/api/cases/{case['id']}/evidence", json=payload, headers=auth).json()
    assert first["created"] is True
    assert second["created"] is False
    assert first["evidence"]["id"] == second["evidence"]["id"]

    found = client.get(f"/api/cases/{case['id']}/evidence?q=needle").json()
    assert any(e["id"] == first["evidence"]["id"] for e in found["evidence"])
    assert found["fts"] is True


def test_evidence_export_and_metadata(client, auth, case):
    response = client.post(
        f"/api/cases/{case['id']}/evidence",
        json={"source": "Export", "method": "manual", "content": "linea1\nlinea2", "confidence": 0.2},
        headers=auth,
    )
    evidence_id = response.json()["evidence"]["id"]
    patched = client.patch(
        f"/api/evidence/{evidence_id}",
        json={"verification": "verified", "confidence": 0.9, "notes": "revisada"},
        headers=auth,
    )
    assert patched.status_code == 200
    assert patched.json()["verification"] == "verified"
    exported = client.get(f"/api/cases/{case['id']}/evidence/export")
    assert exported.status_code == 200
    assert "sha256" in exported.text
    assert "Export" in exported.text


def test_evidence_validation(client, auth, case):
    bad_verification = client.post(
        f"/api/cases/{case['id']}/evidence",
        json={"source": "X", "method": "manual", "content": "y", "verification": "invented"},
        headers=auth,
    )
    assert bad_verification.status_code == 201
    assert bad_verification.json()["evidence"]["verification"] == "unverified"

    missing_case = client.post(
        "/api/cases/999999/evidence",
        json={"source": "X", "method": "manual", "content": "y"},
        headers=auth,
    )
    assert missing_case.status_code == 404
