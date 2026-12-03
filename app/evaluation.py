"""Motor 17 — Scientific Evaluation Lab.

Dataset sintético y determinista, ground truth controlado y métricas
reproducibles. No se presentan resultados inventados: cada ejecución guarda su
configuración, duración y métricas.
"""

from __future__ import annotations

import hashlib
import random
import statistics
import time
from typing import Any, Iterable

from .db import db
from .entity_resolution import score_candidate
from .intel_store import jdump, jload, new_id, now, rows
from .rag import validate_citations


def _safe_div(a: float, b: float) -> float:
    return round(a / b, 4) if b else 0.0


def binary_metrics(pairs: Iterable[tuple[float, int]], threshold: float = 0.5) -> dict:
    """pairs = (score, ground_truth 0/1)."""
    pairs = list(pairs)
    tp = fp = tn = fn = 0
    brier_sum = 0.0
    for score, truth in pairs:
        predicted = 1 if score >= threshold else 0
        if predicted == 1 and truth == 1:
            tp += 1
        elif predicted == 1 and truth == 0:
            fp += 1
        elif predicted == 0 and truth == 0:
            tn += 1
        else:
            fn += 1
        brier_sum += (max(0.0, min(1.0, score)) - truth) ** 2
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    return {
        "n": len(pairs),
        "threshold": threshold,
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0.0,
        "false_positive_rate": _safe_div(fp, fp + tn),
        "false_negative_rate": _safe_div(fn, fn + tp),
        "accuracy": _safe_div(tp + tn, len(pairs)),
        "brier_score": round(brier_sum / len(pairs), 4) if pairs else None,
    }


def calibration(pairs: Iterable[tuple[float, int]], bins: int = 10) -> dict:
    pairs = list(pairs)
    if not pairs:
        return {"ece": None, "bins": [], "n": 0}
    buckets: list[list[tuple[float, int]]] = [[] for _ in range(bins)]
    for score, truth in pairs:
        idx = min(bins - 1, max(0, int(max(0.0, min(1.0, score)) * bins)))
        buckets[idx].append((score, truth))
    out = []
    ece = 0.0
    for idx, bucket in enumerate(buckets):
        if not bucket:
            continue
        avg_conf = statistics.fmean(s for s, _ in bucket)
        accuracy = statistics.fmean(t for _, t in bucket)
        weight = len(bucket) / len(pairs)
        ece += weight * abs(avg_conf - accuracy)
        out.append({"bin": idx, "n": len(bucket), "avg_confidence": round(avg_conf, 3),
                    "accuracy": round(accuracy, 3)})
    return {"ece": round(ece, 4), "bins": out, "n": len(pairs),
            "interpretation": "ECE bajo indica mejor calibración; no demuestra validez externa"}


def synthetic_entity_dataset(seed: int = 42, pairs_per_class: int = 80) -> list[dict]:
    """Genera pares etiquetados sin usar datos personales reales."""
    rng = random.Random(seed)
    names = ["alex", "maria", "juan", "lucia", "pedro", "ana", "diego", "sofia", "raul", "elena"]
    suffixes = ["", "_", ".", "oficial", "backup", "real", "dev"]
    out = []
    for i in range(pairs_per_class):
        base = names[i % len(names)] + str(i)
        variant = base + rng.choice(suffixes)
        out.append({
            "a": {"id": f"a{i}", "type": "username", "value": base, "attrs": {"Ciudad": "Santiago"}},
            "b": {"id": f"b{i}", "type": "username", "value": variant, "attrs": {"Ciudad": "Santiago"}},
            "label": 1,
        })
        other = names[(i + 3) % len(names)] + str(i + 1000)
        out.append({
            "a": {"id": f"c{i}", "type": "username", "value": base, "attrs": {"Ciudad": "Santiago"}},
            "b": {"id": f"d{i}", "type": "username", "value": other, "attrs": {"Ciudad": "Lima"}},
            "label": 0,
        })
    # Casos homónimos: mismo alias normalizado, sin identificador fuerte.
    for i in range(max(10, pairs_per_class // 4)):
        out.append({
            "a": {"id": f"h{i}a", "type": "person", "value": "Alex Perez", "attrs": {"Ciudad": "Santiago"}},
            "b": {"id": f"h{i}b", "type": "person", "value": "alex  perez", "attrs": {"Ciudad": "Valparaiso"}},
            "label": 1,
        })
    return out


def evaluate_entity_resolution(seed: int = 42) -> dict:
    started = time.perf_counter()
    dataset = synthetic_entity_dataset(seed)
    pairs = []
    details = []
    for item in dataset:
        result = score_candidate(item["a"], item["b"])
        score = result.get("score", 0.0) if result.get("eligible") else 0.05
        pairs.append((score, item["label"]))
        details.append({"score": score, "label": item["label"], "eligible": result.get("eligible", False)})
    metrics = binary_metrics(pairs, threshold=0.55)
    calib = calibration(pairs)
    duration = time.perf_counter() - started
    return {
        "name": "entity_resolution_synthetic",
        "dataset": {"kind": "synthetic", "seed": seed, "n": len(dataset), "labels": "controlled"},
        "metrics": {**metrics, "calibration_ece": calib["ece"]},
        "calibration": calib,
        "duration_seconds": round(duration, 4),
        "limitations": ["Dataset sintético; no sustituye una validación con casos reales autorizados"],
    }


def evaluate_citation_accuracy(case_id: int, cited: Iterable[str]) -> dict:
    cited = list(dict.fromkeys(cited))
    check = validate_citations(cited, case_id)
    total = len(cited) or 1
    return {
        "case_id": case_id,
        "cited": len(cited),
        "valid": len(check["valid"]),
        "invalid": check["invalid"],
        "citation_accuracy": round(len(check["valid"]) / total, 4),
        "note": "Mide existencia de la cita, no que la cita respalde la afirmación",
    }


def graph_benchmark(nodes: int = 1000, edges: int = 2500, seed: int = 7) -> dict:
    from .graph_intel import _communities, _pagerank, _betweenness

    rng = random.Random(seed)
    ids = [f"n{i}" for i in range(nodes)]
    pairs = []
    for _ in range(edges):
        a, b = rng.sample(ids, 2)
        pairs.append((a, b))
    started = time.perf_counter()
    communities = _communities(ids, pairs)
    pagerank = _pagerank(ids, pairs)
    betweenness = _betweenness(ids, pairs)
    duration = time.perf_counter() - started
    return {
        "nodes": nodes,
        "edges": len(pairs),
        "communities": len(communities),
        "pagerank_nodes": len(pagerank),
        "betweenness_nodes": len(betweenness),
        "duration_seconds": round(duration, 4),
        "budget_seconds": 15,
        "passed": duration < 15,
    }


def report_consistency(case_id: int) -> dict:
    """Comprueba que las cifras del informe coincidan con la base de datos."""
    from .reports import build_bundle

    bundle = build_bundle(case_id)
    with db.lock:
        counts = {
            "entities": db.conn.execute("SELECT COUNT(*) AS n FROM entities WHERE case_id=?", (case_id,)).fetchone()["n"],
            "evidence": db.conn.execute("SELECT COUNT(*) AS n FROM evidence WHERE case_id=?", (case_id,)).fetchone()["n"],
            "relations": db.conn.execute("SELECT COUNT(*) AS n FROM edges WHERE case_id=?", (case_id,)).fetchone()["n"],
        }
    reported = bundle.get("counts") or {}
    mismatches = {k: {"reported": reported.get(k), "database": v} for k, v in counts.items()
                  if reported.get(k) is not None and reported.get(k) != v}
    return {"case_id": case_id, "database": counts, "report": reported,
            "consistent": not mismatches, "mismatches": mismatches}


def run_all(case_id: int | None = None, *, persist: bool = True) -> dict:
    started = time.perf_counter()
    results = {
        "entity_resolution": evaluate_entity_resolution(),
        "graph": graph_benchmark(),
    }
    if case_id:
        results["citations"] = evaluate_citation_accuracy(case_id, [])
        results["report_consistency"] = report_consistency(case_id)
    duration = time.perf_counter() - started
    record = {
        "id": new_id(),
        "name": "evaluation_suite",
        "dataset": "synthetic+case",
        "metrics": jdump(results),
        "config": jdump({"case_id": case_id, "python_seed": 42}),
        "duration": duration,
        "created": now(),
    }
    if persist:
        with db.lock:
            db.conn.execute("INSERT INTO evaluation_runs(id, name, dataset, metrics, config, duration, created) "
                            "VALUES(?,?,?,?,?,?,?)",
                            (record["id"], record["name"], record["dataset"], record["metrics"],
                             record["config"], record["duration"], record["created"]))
            db._commit()
    return {**record, "metrics": results, "config": {"case_id": case_id}, "created_at": record["created"]}


def history(limit: int = 50) -> list[dict]:
    with db.lock:
        items = rows(db.conn, "SELECT * FROM evaluation_runs ORDER BY created DESC LIMIT ?", (min(limit, 200),))
    for item in items:
        item["metrics"] = jload(item.get("metrics"), {})
        item["config"] = jload(item.get("config"), {})
    return items
