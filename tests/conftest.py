"""Configuración de pruebas: datos aislados y cliente HTTP local."""

import os
import re
import shutil
import tempfile
import time

_TEST_DIR = tempfile.mkdtemp(prefix="ofh-tests-")
os.environ["OSINT_DATA_DIR"] = _TEST_DIR
os.environ["OSINT_DISABLE_KEYRING"] = "1"
os.environ.setdefault("OSINT_LOG_LEVEL", "WARNING")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False) as test_client:
        yield test_client
    shutil.rmtree(_TEST_DIR, ignore_errors=True)


@pytest.fixture(scope="session")
def auth(client):
    html = client.get("/").text
    token = re.search(r'name="osint-token" content="([^"]+)"', html).group(1)
    return {"X-Osint-Token": token}


@pytest.fixture()
def case(client, auth):
    response = client.post("/api/cases", json={"name": "Caso de prueba " + str(time.time())}, headers=auth)
    assert response.status_code == 200, response.text
    return response.json()


