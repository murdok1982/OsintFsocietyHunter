"""Motor 05 — Graph Intelligence escalable y explicable.

- Comunidades, PageRank, centralidad de grado e intermediación.
- Caminos y análisis de infraestructura compartida.
- Detección de anomalías estructurales.
- Grafo temporal y advertencia de falsos positivos por acumulación de aristas débiles.
- Topes explícitos para grafos grandes con muestreo declarado.
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from typing import Any, Iterable

from .db import db

try:  # NetworkX es una dependencia existente, pero el motor no depende de ella para funcionar.
    import networkx as nx
except ImportError:  # pragma: no cover
    nx = None

MAX_NODES = 20_000
MAX_EDGES = 60_000
BETWEENNESS_SAMPLE_NODES = 1_200

WEAK_LABELS = {"relacionado", "posible_misma_entidad", "uses_alias", "shares_infrastructure"}
STRONG_LABELS = {"registrado_en", "pertenece_a", "resuelve_a", "certificado_para", "alias_confirmado"}


def _confidence(label: str, source: str) -> tuple[float, str]:
    if source == "manual":
        return 0.9, "Arista introducida manualmente por el analista"
    if label in STRONG_LABELS:
        return 0.72, f"Relación estructural fuerte: {label}"
    if label in WEAK_LABELS:
        return 0.38, f"Relación débil: {label}; no confirma identidad"
    return 0.5, f"Relación observada: {label}"


def _edges_raw(case_id: int) -> tuple[list[dict], list[dict]]:
    graph = db.graph(case_id)
    entities = {e["id"]: e for e in graph["entities"]}
    edges = []
    for edge in graph["edges"]:
        if edge["src"] not in entities or edge["dst"] not in entities:
            continue
        confidence, why = _confidence(edge.get("label", ""), edge.get("source", ""))
        edges.append({
            "src": edge["src"],
            "dst": edge["dst"],
            "label": edge.get("label", ""),
            "source": edge.get("source", ""),
            "confidence": confidence,
            "explanation": why,
            "evidence": [entities[edge["src"]].get("value"), entities[edge["dst"]].get("value")],
        })
    return list(entities.values()), edges


def analyze(case_id: int, *, max_nodes: int = MAX_NODES, max_edges: int = MAX_EDGES) -> dict:
    entities, edges = _edges_raw(case_id)
    truncated = False
    if len(entities) > max_nodes:
        entities = entities[:max_nodes]
        truncated = True
    allowed = {e["id"] for e in entities}
    edges = [e for e in edges if e["src"] in allowed and e["dst"] in allowed]
    if len(edges) > max_edges:
        edges = edges[:max_edges]
        truncated = True

    ids = [e["id"] for e in entities]
    pairs = [(e["src"], e["dst"]) for e in edges]
    degree: dict[str, int] = {i: 0 for i in ids}
    adjacency: dict[str, set[str]] = defaultdict(set)
    edge_weight: dict[str, float] = defaultdict(float)
    for e in edges:
        degree[e["src"]] = degree.get(e["src"], 0) + 1
        degree[e["dst"]] = degree.get(e["dst"], 0) + 1
        adjacency[e["src"]].add(e["dst"])
        adjacency[e["dst"]].add(e["src"])
        edge_weight[e["src"]] += e["confidence"]
        edge_weight[e["dst"]] += e["confidence"]

    communities = _communities(ids, pairs)
    pagerank = _pagerank(ids, pairs)
    betweenness = _betweenness(ids, pairs)

    weak_edges = [e for e in edges if e["confidence"] < 0.45]
    weak_ratio = len(weak_edges) / len(edges) if edges else 0.0

    anomalies = []
    if len(ids) >= 5:
        values = list(degree.values())
        mean = statistics.fmean(values)
        stdev = statistics.pstdev(values) or 1.0
        for node, value in degree.items():
            z = (value - mean) / stdev
            if z >= 3.0:
                anomalies.append({
                    "type": "degree_outlier",
                    "node": node,
                    "z_score": round(z, 2),
                    "detail": "Nodo con grado muy superior a la media; revisar si es un hub legítimo o un artefacto de recolección",
                })

    return {
        "case_id": case_id,
        "counts": {"entities": len(ids), "edges": len(edges), "truncated": truncated},
        "communities": communities,
        "pagerank": _top(pagerank),
        "betweenness": _top(betweenness),
        "degree": _top({k: float(v) for k, v in degree.items()}),
        "anomalies": anomalies,
        "weak_relationships": {
            "count": len(weak_edges),
            "ratio": round(weak_ratio, 3),
            "warning": (
                "Alta proporción de relaciones débiles: no acumular evidencia débil como si fuera confirmación"
                if weak_ratio > 0.5 else "Proporción de relaciones débiles dentro de lo esperado"
            ),
        },
        "edges": edges,
        "limits": {"max_nodes": max_nodes, "max_edges": max_edges, "betweenness_sample": BETWEENNESS_SAMPLE_NODES},
        "note": "Las comunidades y centralidades describen estructura, no identidad ni culpabilidad",
    }


def _top(mapping: dict[str, float], n: int = 15) -> list[dict]:
    return [
        {"node": key, "value": round(float(value), 5)}
        for key, value in sorted(mapping.items(), key=lambda kv: kv[1], reverse=True)[:n]
    ]


def _adjacency(ids: list[str], pairs: Iterable[tuple[str, str]]) -> dict[str, set[str]]:
    adj: dict[str, set[str]] = {i: set() for i in ids}
    for a, b in pairs:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    return adj


def _communities(ids: list[str], pairs: list[tuple[str, str]]) -> list[dict]:
    if nx is not None and ids:
        graph = nx.Graph()
        graph.add_nodes_from(ids)
        graph.add_edges_from(pairs)
        try:
            groups = list(nx.algorithms.community.greedy_modularity_communities(graph))
        except Exception:  # pragma: no cover - grafo degenerado
            groups = []
        if groups:
            return [
                {"id": idx + 1, "size": len(group), "members": sorted(group)[:50]}
                for idx, group in enumerate(sorted(groups, key=len, reverse=True))
            ]
    # Fallback: componentes conexas.
    adj = _adjacency(ids, pairs)
    seen: set[str] = set()
    groups = []
    for node in ids:
        if node in seen:
            continue
        stack = [node]
        component = set()
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            component.add(cur)
            stack.extend(adj.get(cur, ()))
        groups.append(component)
    groups.sort(key=len, reverse=True)
    return [{"id": i + 1, "size": len(g), "members": sorted(g)[:50]} for i, g in enumerate(groups)]


def _pagerank(ids: list[str], pairs: list[tuple[str, str]], iterations: int = 30) -> dict[str, float]:
    if nx is not None and ids:
        graph = nx.Graph()
        graph.add_nodes_from(ids)
        graph.add_edges_from(pairs)
        try:
            return dict(nx.pagerank(graph, alpha=0.85, max_iter=iterations))
        except Exception:  # pragma: no cover
            pass
    n = len(ids) or 1
    rank = {i: 1.0 / n for i in ids}
    adj = _adjacency(ids, pairs)
    for _ in range(iterations):
        new = {i: 0.15 / n for i in ids}
        for node in ids:
            neighbors = adj.get(node) or set()
            if not neighbors:
                for other in ids:
                    new[other] += 0.85 * rank[node] / n
                continue
            share = 0.85 * rank[node] / len(neighbors)
            for other in neighbors:
                new[other] += share
        rank = new
    return rank


def _betweenness(ids: list[str], pairs: list[tuple[str, str]]) -> dict[str, float]:
    if nx is not None and ids:
        graph = nx.Graph()
        graph.add_nodes_from(ids)
        graph.add_edges_from(pairs)
        try:
            k = min(len(ids), BETWEENNESS_SAMPLE_NODES if len(ids) > BETWEENNESS_SAMPLE_NODES else None)
            return dict(nx.betweenness_centrality(graph, k=k, normalized=True, seed=42))
        except Exception:  # pragma: no cover
            pass
    return {i: 0.0 for i in ids}


def shortest_path(case_id: int, src: str, dst: str, *, max_depth: int = 8) -> dict:
    entities, edges = _edges_raw(case_id)
    pairs = [(e["src"], e["dst"]) for e in edges]
    adj = _adjacency([e["id"] for e in entities], pairs)
    if src not in adj or dst not in adj:
        raise KeyError("Entidad no encontrada")
    previous: dict[str, str | None] = {src: None}
    queue = [src]
    depth = {src: 0}
    while queue:
        node = queue.pop(0)
        if node == dst or depth[node] >= max_depth:
            continue
        for other in adj.get(node, ()):
            if other in previous:
                continue
            previous[other] = node
            depth[other] = depth[node] + 1
            queue.append(other)
    if dst not in previous:
        return {"found": False, "src": src, "dst": dst, "path": [], "note": "Sin camino dentro del límite"}
    path = []
    cur: str | None = dst
    while cur is not None:
        path.append(cur)
        cur = previous[cur]
    path.reverse()
    edge_map = {(e["src"], e["dst"]): e for e in edges}
    explanations = []
    for a, b in zip(path, path[1:]):
        edge = edge_map.get((a, b)) or edge_map.get((b, a))
        if edge:
            explanations.append(edge)
    return {"found": True, "src": src, "dst": dst, "path": path, "edges": explanations}


def shared_infrastructure(case_id: int) -> list[dict]:
    entities = {e["id"]: e for e in db.graph(case_id)["entities"]}
    _, edges = _edges_raw(case_id)
    infra = {eid for eid, e in entities.items() if e["type"] in {"domain", "ip", "asn", "organization", "certificate"}}
    peers: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        if edge["src"] in infra:
            peers[edge["src"]].add(edge["dst"])
        if edge["dst"] in infra:
            peers[edge["dst"]].add(edge["src"])
    out = []
    for infra_id, nodes in peers.items():
        humans = [n for n in nodes if entities.get(n, {}).get("type") in {"person", "username", "account", "email"}]
        if len(humans) >= 2:
            out.append({
                "infrastructure": infra_id,
                "label": entities[infra_id].get("value"),
                "linked_identities": sorted(humans),
                "count": len(humans),
                "note": "Compartir infraestructura no implica la misma persona",
                "confidence": round(min(0.8, 0.35 + 0.08 * len(humans)), 3),
            })
    return sorted(out, key=lambda x: x["count"], reverse=True)


def temporal_graph(case_id: int, *, at: float | None = None) -> dict:
    from .temporal_intel import list_relations

    relations = list_relations(case_id, active_at=at, limit=1000)
    nodes = sorted({r["src"] for r in relations} | {r["dst"] for r in relations})
    return {
        "case_id": case_id,
        "at": at,
        "nodes": nodes,
        "edges": [
            {**r, "weight": r.get("confidence", 0.5)} for r in relations
        ],
        "counts": {"nodes": len(nodes), "edges": len(relations)},
        "note": "Grafo filtrado por vigencia; las relaciones sin ventana temporal se consideran vigentes si fueron observadas",
    }


def aggregate_score(analysis: dict) -> dict:
    """Puntuación estructural agregada, explícitamente no probabilística."""
    edge_count = max(1, analysis["counts"]["edges"])
    density = edge_count / max(1, analysis["counts"]["entities"])
    weak = analysis["weak_relationships"]["ratio"]
    score = max(0.0, min(1.0, 0.5 + 0.2 * math.tanh(density / 3) - 0.3 * weak))
    return {
        "structural_score": round(score, 3),
        "kind": "structural_heuristic",
        "explanation": [
            f"Densidad media: {density:.2f} aristas/entidad",
            f"Proporción de aristas débiles: {weak:.0%}",
            "No es una probabilidad de identidad ni de culpabilidad",
        ],
    }
