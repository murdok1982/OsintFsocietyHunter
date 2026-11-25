import time

from app.db import db
from app.engine import engine

from tests.helpers import wait_job


def _entity(client, auth, case, value="jobuser"):
    return client.post(
        f"/api/cases/{case['id']}/entities",
        json={"value": value, "type": "username"},
        headers=auth,
    ).json()


def test_job_persisted_events_and_replay(client, auth, case):
    entity = _entity(client, auth, case, "jobuser")
    response = client.post(
        f"/api/cases/{case['id']}/scan",
        json={"entity_id": entity["id"], "modules": [], "depth": 0},
        headers=auth,
    )
    assert response.status_code == 200
    job_id = response.json()["job_id"]
    job = wait_job(client, job_id)
    assert job["status"] == "done"
    assert any(ev["payload"]["type"] == "job_started" for ev in job["events"])
    assert any(ev["payload"]["type"] == "done" for ev in job["events"])

    # Simular reinicio: eliminar el job en memoria y leer desde SQLite.
    engine.jobs.pop(job_id, None)
    persisted = client.get(f"/api/jobs/{job_id}")
    assert persisted.status_code == 200
    assert persisted.json()["status"] == "done"
    replay = client.get(f"/api/jobs/{job_id}/events")
    assert replay.status_code == 200
    assert "job_started" in replay.text


def test_interrupted_job_can_resume(client, auth, case):
    entity = _entity(client, auth, case, "resumeuser")
    response = client.post(
        f"/api/cases/{case['id']}/scan",
        json={"entity_id": entity["id"], "modules": [], "depth": 0},
        headers=auth,
    )
    job_id = response.json()["job_id"]
    wait_job(client, job_id)
    engine.jobs.pop(job_id, None)
    db.set_job_status(job_id, "interrupted", "reinicio simulado")

    resumed = client.post(f"/api/jobs/{job_id}/resume", headers=auth)
    assert resumed.status_code == 200, resumed.text
    job = wait_job(client, job_id)
    assert job["status"] == "done"
    assert any(ev["payload"]["type"] == "job_resumed" for ev in job["events"])


def test_resume_validation_and_unknown_job(client, auth, case):
    missing = client.post("/api/jobs/doesnotexist/resume", headers=auth)
    assert missing.status_code == 404

    entity = _entity(client, auth, case, "brokenresume")
    response = client.post(
        f"/api/cases/{case['id']}/scan",
        json={"entity_id": entity["id"], "modules": [], "depth": 0},
        headers=auth,
    )
    job_id = response.json()["job_id"]
    wait_job(client, job_id)
    engine.jobs.pop(job_id, None)
    db.set_job_status(job_id, "interrupted")
    # La entidad ya no existe: no debe reanudarse.
    client.post(f"/api/cases/{case['id']}/entities/delete", json={"ids": [entity["id"]]}, headers=auth)
    resumed = client.post(f"/api/jobs/{job_id}/resume", headers=auth)
    assert resumed.status_code == 409


def test_cancel_unknown_and_case_jobs_list(client, auth, case):
    unknown = client.post("/api/jobs/nope/cancel", headers=auth)
    assert unknown.status_code == 404
    listing = client.get(f"/api/cases/{case['id']}/jobs")
    assert listing.status_code == 200
    assert isinstance(listing.json()["jobs"], list)
