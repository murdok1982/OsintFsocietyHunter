import time


def wait_job(client, job_id, timeout=10.0):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        response = client.get(f"/api/jobs/{job_id}")
        assert response.status_code == 200, response.text
        last = response.json()
        if last["status"] != "running":
            return last
        time.sleep(0.05)
    raise AssertionError(f"El job no terminó: {last}")
