"""Motor de correlación explicable: alias, infraestructura, comunidades y anomalías.

Regla de oro: una correlación es una *hipótesis candidata*, nunca una identidad
confirmada. Toda relación incluye método, confianza calibrada, justificación y
evidencias cuando existen.
"""

from __future__ import annotations

import math
import re
import statistics
import time
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher
from typing import Iterable

from .db import db
from .metrics import metrics

try:  # pragma: no cover - depende del entorno
    import networkx as nx
except Exception:  # noqa: BLE001
    nx = None

LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "9": "g", "@": "a", "$": "s"})
NON_ALNUM = re.compile(r"[^a-z0-9]+")

RELATION_TYPES = {
    "misma foto de perfil": "same_photo",
    "misma clave ssh": "shared_ssh_key",
    "enlaza a": "self_link",
    "menciona": "mentions",
    "mencionado en": "mentions",
    "alojada en": "hosted_on",
    "resuelve a": "resolves_to",
    "subdominio de": "subdomain_of",
    "cuenta": "account_of",
    "usuario": "uses_alias",
    "autor": "authored_by",
    "propietario": "owned_by",
    "tomada en": "located_at",
    "registrado en": "registered_on",
    "certificado": "certificate_for",
}


def normalize_alias(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").lower()).encode("ascii", "ignore").decode()
    text = text.translate(LEET)
    text = NON_ALNUM.sub("", text)
    return re.sub(r"(.)\1{2,}", r"\1", text)


def alias_similarity(a: str, b: str) -> tuple[float, str]:
    na, nb = normalize_alias(a), normalize_alias(b)
    if not na or not nb:
        return 0.0, "alias vacío"
    if na == nb:
        return 1.0, "misma raíz normalizada"
    if min(len(na), len(nb)) < 4:
        return 0.0, "alias demasiado corto"
    ratio = SequenceMatcher(None, na, nb).ratio()
    if (na.startswith(nb) or nb.startswith(na)) and min(len(na), len(nb)) >= 5:
        ratio = max(ratio, 0.86)
    return round(ratio, 3), f"similitud de alias {ratio:.2f}"


def _edge_type(label: str) -> str:
    key = str(label or "").strip().lower()
    return RELATION_TYPES.get(key, re.sub(r"\s+", "_", key)[:40] or "related_to")


def _clamp(value: float, low: float = 0.05, high: float = 0.95) -> float:
    return round(max(low, min(high, value)), 3)


class _UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra

    def groups(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = defaultdict(list)
        for key in list(self.parent):
            out[self.find(key)].append(key)
        return out


def _fallback_communities(nodes: Iterable[str], edges: Iterable[tuple[str, str]]) -> list[set[str]]:
    adj: dict[str, set[str]] = {n: set() for n in nodes}
    for a, b in edges:
        if a in adj and b in adj and a != b:
            adj[a].add(b)
            adj[b].add(a)
    labels = {n: i for i, n in enumerate(adj)}
    for _ in range(12):
        changed = False
        for node in adj:
            if not adj[node]:
                continue
            counts: dict[int, int] = defaultdict(int)
            for nb in adj[node]:
                counts[labels[nb]] += 1
            best = max(counts.items(), key=lambda kv: (kv[1], -kv[0]))[0]
            if best != labels[node]:
                labels[node] = best
                changed = True
        if not changed:
            break
    groups: dict[int, set[str]] = defaultdict(set)
    for node, label in labels.items():
        groups[label].add(node)
    return list(groups.values())


def _fallback_pagerank(nodes: list[str], edges: list[tuple[str, str]], iterations: int = 25) -> dict[str, float]:
    n = max(1, len(nodes))
    rank = {node: 1.0 / n for node in nodes}
    adj: dict[str, list[str]] = defaultdict(list)
    for a, b in edges:
        if a in rank and b in rank and a != b:
            adj[a].append(b)
    for _ in range(iterations):
        nxt = {node: 0.15 / n for node in nodes}
        dangling = 0.0
        for node in nodes:
            if adj[node]:
                share = 0.85 * rank[node] / len(adj[node])
                for nb in adj[node]:
                    nxt[nb] += share
            else:
                dangling += rank[node]
        if dangling:
            extra = 0.85 * dangling / n
            for node in nodes:
                nxt[node] += extra
        rank = nxt
    return rank


def _build_graph(graph: dict):
    ids = [e["id"] for e in graph["entities"]]
    id_set = set(ids)
    pairs = [(e["src"], e["dst"]) for e in graph["edges"] if e["src"] in id_set and e["dst"] in id_set]
    if nx is not None:
        g = nx.Graph()
        g.add_nodes_from(ids)
        g.add_edges_from((a, b) for a, b in pairs if a != b)
        return g, ids, pairs
    return None, ids, pairs


def _communities(graph, nodes: list[str], pairs: list[tuple[str, str]]) -> list[set[str]]:
    if graph is not None and nodes:
        try:
            if hasattr(nx.algorithms.community, "louvain_communities"):
                return [set(c) for c in nx.algorithms.community.louvain_communities(graph, seed=42)]
            return [set(c) for c in nx.algorithms.community.greedy_modularity_communities(graph)]
        except Exception:  # noqa: BLE001
            pass
    return _fallback_communities(nodes, pairs)


def _centrality(graph, nodes: list[str], pairs: list[tuple[str, str]]) -> tuple[dict[str, float], dict[str, float]]:
    if graph is not None and nodes:
        try:
            degree = {n: float(d) for n, d in graph.degree()}
            pagerank = nx.pagerank(graph, alpha=0.85, max_iter=100, tol=1e-6)
            return degree, pagerank
        except Exception:  # noqa: BLE001
            pass
    degree: dict[str, int] = defaultdict(int)
    for a, b in pairs:
        if a != b:
            degree[a] += 1
            degree[b] += 1
    return {n: float(degree.get(n, 0)) for n in nodes}, _fallback_pagerank(nodes, pairs)


def _label(entity: dict) -> str:
    return str(entity.get("label") or entity.get("value") or entity.get("id"))


def _confidence_for_edge(label: str, source: str, attrs: dict | None = None) -> tuple[float, str]:
    label_l = str(label or "").lower()
    if "misma foto" in label_l:
        return 0.9, "Hash perceptual de la misma imagen de perfil"
    if "misma clave" in label_l:
        return 0.92, "Misma clave SSH pública"
    if source == "manual":
        return 0.75, "Relación creada manualmente por el analista"
    if "menciona" in label_l:
        return 0.45, "Mención textual; puede ser un homónimo"
    return 0.55, "Relación observada por un adaptador OSINT"


def correlate(case_id: int) -> dict:
    started = time.perf_counter()
    graph = db.graph(case_id)
    entities = {e["id"]: e for e in graph["entities"]}
    evidence_map = db.evidence_ids_by_entity(case_id)
    relations: list[dict] = []
    seen_rel: set[tuple[str, str, str]] = set()

    def add_relation(src: str, dst: str, rtype: str, method: str, confidence: float, explanation: str,
                     sources: list[str] | None = None, status: str = "candidate") -> None:
        if src == dst or src not in entities or dst not in entities:
            return
        key = (src, dst, rtype) if src < dst else (dst, src, rtype)
        if key in seen_rel:
            return
        seen_rel.add(key)
        evidence = []
        for eid in (src, dst):
            evidence.extend(evidence_map.get(eid, []))
        relations.append({
            "id": f"rel:{len(relations)+1}",
            "src": src,
            "dst": dst,
            "type": rtype,
            "method": method,
            "confidence": _clamp(confidence),
            "explanation": explanation,
            "sources": sources or ["correlación"],
            "evidence": list(dict.fromkeys(evidence))[:10],
            "status": status,
            "verification": "verified" if status == "verified" else "unverified",
        })

    # 1. Relaciones observadas por adaptadores.
    for edge in graph["edges"]:
        src, dst = edge["src"], edge["dst"]
        if src not in entities or dst not in entities:
            continue
        conf, why = _confidence_for_edge(edge["label"], edge.get("source") or "")
        status = "verified" if edge.get("source") == "manual" else "candidate"
        add_relation(src, dst, _edge_type(edge["label"]), f"adapter:{edge.get('source') or 'unknown'}",
                     conf, f"{edge['label']}: {why}", [edge.get("source") or "adaptador"], status)

    # 2. Alias: agrupación por similitud (comparaciones acotadas por prefijo).
    usernames = [e for e in graph["entities"] if e["type"] == "username"]
    buckets: dict[str, list[dict]] = defaultdict(list)
    for ent in usernames:
        norm = normalize_alias(ent["value"])
        if len(norm) >= 4:
            buckets[norm[:2]].append(ent)
    for bucket in buckets.values():
        for i in range(len(bucket)):
            for j in range(i + 1, min(len(bucket), i + 60)):
                a, b = bucket[i], bucket[j]
                score, why = alias_similarity(a["value"], b["value"])
                if score >= 0.86:
                    add_relation(a["id"], b["id"], "uses_alias", "alias_similarity", 0.35 + 0.55 * score,
                                 f"«{a['value']}» y «{b['value']}» comparten raíz ({why}); hipótesis pendiente de verificación")

    # 3. Infraestructura compartida: dominio/IP/ASN con 2+ cuentas o usuarios conectados.
    infra_types = {"domain", "ip", "asn", "organization", "email", "phone"}
    adjacency: dict[str, list[dict]] = defaultdict(list)
    for edge in graph["edges"]:
        src, dst = edge["src"], edge["dst"]
        if src in entities and dst in entities:
            adjacency[src].append(entities[dst])
            adjacency[dst].append(entities[src])
    for infra_id, ent in entities.items():
        if ent["type"] not in infra_types:
            continue
        peers = [p for p in adjacency.get(infra_id, []) if p["type"] in ("account", "username", "person")]
        uniq = {p["id"]: p for p in peers}
        if len(uniq) < 2:
            continue
        peer_list = list(uniq.values())
        for i in range(len(peer_list)):
            for j in range(i + 1, min(len(peer_list), i + 12)):
                a, b = peer_list[i], peer_list[j]
                add_relation(
                    a["id"], b["id"], "shares_infrastructure", "shared_infrastructure",
                    0.42 + min(0.25, 0.06 * len(uniq)),
                    f"Ambos están conectados a {ent['type']} «{_label(ent)}»; no implica la misma persona",
                    [ent["type"]],
                )

    # 4. Fotos y claves SSH ya cubiertas; se eleva la confianza si comparten alias + foto.
    photo_pairs = {(r["src"], r["dst"]) for r in relations if r["type"] == "same_photo"}
    alias_pairs = {(r["src"], r["dst"]) for r in relations if r["type"] == "uses_alias"}
    for a, b in photo_pairs & alias_pairs:
        for rel in relations:
            if {rel["src"], rel["dst"]} == {a, b}:
                rel["confidence"] = _clamp(rel["confidence"] + 0.05)
                rel["explanation"] += " · Coincide además el alias normalizado"

    # 5. Comunidades, centralidad y anomalías.
    g, nodes, pairs = _build_graph(graph)
    communities = _communities(g, nodes, pairs)
    degree, pagerank = _centrality(g, nodes, pairs)
    community_of: dict[str, int] = {}
    community_payload = []
    for idx, members in enumerate(sorted(communities, key=len, reverse=True), start=1):
        for node in members:
            community_of[node] = idx
        community_payload.append({
            "id": f"community:{idx}",
            "size": len(members),
            "members": sorted(members)[:60],
            "label": f"Comunidad {idx}",
            "top_entities": sorted(
                members, key=lambda n: degree.get(n, 0), reverse=True
            )[:8],
        })

    degrees = list(degree.values())
    mean_degree = statistics.fmean(degrees) if degrees else 0
    stdev = statistics.pstdev(degrees) if len(degrees) > 1 else 0
    anomalies = []
    for ent in graph["entities"]:
        d = degree.get(ent["id"], 0)
        if d >= 4 and stdev and d > mean_degree + 2.2 * stdev:
            anomalies.append({
                "entity_id": ent["id"], "kind": "hub", "score": round(min(1.0, d / max(1, mean_degree * 3)), 3),
                "explanation": f"Nodo con {int(d)} conexiones, muy por encima de la media ({mean_degree:.1f})",
            })
        if ent.get("root") and d == 0:
            anomalies.append({
                "entity_id": ent["id"], "kind": "isolated_root", "score": 0.6,
                "explanation": "Objetivo raíz sin relaciones; puede faltar recopilación o todas las fuentes fallaron",
            })
        if ent["type"] in ("username", "account") and ent["attrs"].get("_verdict") == "descartada" and d >= 3:
            anomalies.append({
                "entity_id": ent["id"], "kind": "discarded_but_connected", "score": 0.7,
                "explanation": "Entidad descartada por el analista pero con conexiones relevantes; revisar contradicción",
            })

    # 6. Hipótesis y contradicciones.
    hypotheses = []
    roots = [e for e in graph["entities"] if e.get("root")]
    for root in roots[:10]:
        related = [r for r in relations if root["id"] in (r["src"], r["dst"])]
        accounts = [entities[x] for r in related for x in (r["src"], r["dst"])
                    if x != root["id"] and entities.get(x, {}).get("type") in ("account", "username")]
        confirmed = [a for a in accounts if a["attrs"].get("_verdict") == "confirmada"]
        discarded = [a for a in accounts if a["attrs"].get("_verdict") == "descartada"]
        hypotheses.append({
            "id": f"H-{len(hypotheses)+1}",
            "statement": f"El objetivo «{_label(root)}» está vinculado a {len({a['id'] for a in accounts})} identidades digitales candidatas.",
            "status": "candidate",
            "verification": "unverified",
            "confidence": _clamp(0.3 + 0.05 * len(confirmed) if confirmed else 0.3),
            "support": [r["id"] for r in related[:10]] + [eid for a in confirmed for eid in evidence_map.get(a["id"], [])][:5],
            "contradictions": [eid for a in discarded for eid in evidence_map.get(a["id"], [])][:5],
            "note": "No se confirma ninguna identidad sin verificación humana.",
        })
    for rel in [r for r in relations if r["type"] == "uses_alias"][:8]:
        a, b = entities[rel["src"]], entities[rel["dst"]]
        name_a = a["attrs"].get("Nombre") or a["attrs"].get("Nombre visible")
        name_b = b["attrs"].get("Nombre") or b["attrs"].get("Nombre visible")
        contradiction = []
        if name_a and name_b and normalize_alias(str(name_a)) != normalize_alias(str(name_b)):
            contradiction.append(rel["id"])
        hypotheses.append({
            "id": f"H-{len(hypotheses)+1}",
            "statement": f"Los alias «{a['value']}» y «{b['value']}» podrían pertenecer a la misma persona.",
            "status": "candidate",
            "verification": "unverified",
            "confidence": rel["confidence"],
            "support": [rel["id"], *rel["evidence"]],
            "contradictions": contradiction,
            "note": "Coincidencia de alias; comprobar foto, nombre, ubicación y actividad.",
        })

    # 7. Entidades enriquecidas.
    entity_payload = []
    for ent in sorted(graph["entities"], key=lambda e: (pagerank.get(e["id"], 0), degree.get(e["id"], 0)), reverse=True):
        entity_payload.append({
            "id": ent["id"], "type": ent["type"], "label": _label(ent), "value": ent["value"],
            "degree": int(degree.get(ent["id"], 0)),
            "centrality": round(float(pagerank.get(ent["id"], 0)), 6),
            "community": community_of.get(ent["id"]),
            "verification": ent["attrs"].get("_verdict") or ent.get("attrs", {}).get("Verificación") or "unverified",
        })

    central = entity_payload[:10]
    result = {
        "case_id": case_id,
        "generated_at": time.time(),
        "summary": {
            "entities": len(graph["entities"]),
            "relations": len(relations),
            "candidate_relations": sum(1 for r in relations if r["status"] == "candidate"),
            "communities": len(community_payload),
            "anomalies": len(anomalies),
            "hypotheses": len(hypotheses),
            "evidence": sum(len(v) for v in evidence_map.values()),
        },
        "relations": relations,
        "entities": entity_payload,
        "communities": community_payload[:25],
        "central_nodes": central,
        "anomalies": anomalies[:50],
        "hypotheses": hypotheses[:30],
        "contradictions": [a for a in anomalies if a["kind"].startswith("discarded")][:20],
        "methodology": {
            "alias_normalization": "lowercase, transliteración, leet, colapso de repeticiones",
            "similarity": "SequenceMatcher + prefijo común, umbral 0.86",
            "communities": "Louvain/NetworkX con fallback label propagation",
            "centrality": "PageRank + grado",
            "identity_policy": "Toda coincidencia es candidata; 100 reservado a confirmación humana",
        },
    }
    metrics.observe("correlation_duration", time.perf_counter() - started)
    metrics.gauge("correlation_entities", len(graph["entities"]))
    return result
