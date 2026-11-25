import time

from app.correlation import correlate
from app.db import db


def test_correlation_performance_5k_10k():
    case = db.create_case("Rendimiento 5k")
    entities = []
    with db.batch():
        for i in range(5000):
            etype = "username" if i % 3 else "domain" if i % 3 == 0 else "account"
            value = f"perf-user-{i}" if etype != "domain" else f"perf{i}.example"
            entity, _ = db.upsert_entity(case["id"], etype, value, {"Plataforma": f"P{i % 20}"}, root=(i < 20))
            entities.append(entity["id"])
        for i in range(10000):
            src = entities[i % len(entities)]
            dst = entities[(i * 37 + 11) % len(entities)]
            if src != dst:
                db.add_edge(case["id"], src, dst, "relacionado", "performance")

    started = time.perf_counter()
    result = correlate(case["id"])
    elapsed = time.perf_counter() - started
    assert result["summary"]["entities"] == 5000
    assert result["summary"]["relations"] > 0
    assert result["communities"]
    assert elapsed < 15.0, f"Correlación demasiado lenta: {elapsed:.2f}s"
    db.delete_case(case["id"])
