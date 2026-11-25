import asyncio

import pytest

from app.cache import TTLCache
from app.resilience import CircuitBreaker, BreakerState, retry_async

from tests.helpers import wait_job


def test_circuit_breaker_transitions():
    breaker = CircuitBreaker("test", failure_threshold=2, recovery_time=0.01)
    assert breaker.allow()
    breaker.record_failure("boom")
    assert breaker.state is BreakerState.CLOSED
    breaker.record_failure("boom")
    assert breaker.state is BreakerState.OPEN
    assert not breaker.allow()
    import time
    time.sleep(0.02)
    assert breaker.allow()
    assert breaker.state is BreakerState.HALF_OPEN
    breaker.record_success()
    assert breaker.state is BreakerState.CLOSED


@pytest.mark.asyncio
async def test_retry_backoff_with_jitter(monkeypatch):
    calls = {"n": 0}

    async def no_sleep(_):
        return None

    async def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise asyncio.TimeoutError("timeout")
        return "ok"

    monkeypatch.setattr(asyncio, "sleep", no_sleep)
    assert await retry_async(flaky, attempts=3, base_delay=0.001) == "ok"
    assert calls["n"] == 3


@pytest.mark.asyncio
async def test_cache_single_flight():
    cache = TTLCache(ttl=60)
    calls = {"n": 0}

    async def factory():
        calls["n"] += 1
        await asyncio.sleep(0.02)
        return "value"

    results = await asyncio.gather(*(cache.get_or_set("same", factory) for _ in range(8)))
    assert results == ["value"] * 8
    assert calls["n"] == 1
    assert cache.stats()["hits"] >= 1


def test_missing_key_is_skipped(client, auth, case):
    entity = client.post(
        f"/api/cases/{case['id']}/entities",
        json={"value": "example.org", "type": "domain"},
        headers=auth,
    ).json()
    response = client.post(
        f"/api/cases/{case['id']}/scan",
        json={"entity_id": entity["id"], "modules": ["virustotal"], "depth": 0},
        headers=auth,
    )
    assert response.status_code == 200
    wait_job(client, response.json()["job_id"])
    graph = client.get(f"/api/cases/{case['id']}").json()
    virustotal_runs = [r for r in graph["runs"] if r["module"] == "virustotal"]
    assert virustotal_runs
    assert virustotal_runs[-1]["status"] == "skipped"
    assert "clave" in virustotal_runs[-1]["message"].lower()
