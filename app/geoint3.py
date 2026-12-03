"""Motor 06 — GEOINT con precisión, procedencia y controles de privacidad.

Nunca se presenta la geolocalización de una IP como la posición física exacta de
una persona. Cada feature declara su nivel de precisión y la reducción aplicada.
"""

from __future__ import annotations

import hashlib
import math
from typing import Any

from .db import db
from .geoint import collect_locations

LEVELS = ["gps", "street", "city", "region", "country"]
ACCURACY_METERS = {"gps": 10, "street": 150, "city": 5000, "region": 50000, "country": 250000, "unknown": None}
LEGACY_MAP = {
    "exact": "gps",
    "street": "street",
    "city": "city",
    "region": "region",
    "approximate": "city",
    "unknown": "unknown",
}


def normalize_level(precision: str) -> str:
    return LEGACY_MAP.get((precision or "").lower(), "unknown")


def _round(value: float, decimals: int) -> float:
    return round(float(value), decimals)


def _pseudonym(value: str, salt: str = "ofh-local") -> str:
    return "anon-" + hashlib.sha256(f"{salt}:{value}".encode("utf-8")).hexdigest()[:12]


def reduce_feature(feature: dict, level: str) -> dict:
    """Reduce la precisión de una feature a un nivel máximo permitido."""
    if level not in LEVELS:
        raise ValueError("Nivel de precisión no válido")
    current = normalize_level(feature.get("properties", {}).get("precision", "unknown"))
    order = {name: idx for idx, name in enumerate(LEVELS)}
    if current == "unknown" or order.get(current, 0) >= order[level]:
        return feature
    lon, lat = feature["geometry"]["coordinates"]
    decimals = {"gps": 6, "street": 4, "city": 2, "region": 1, "country": 0}[level]
    out = {
        "type": "Feature",
        "id": feature.get("id"),
        "geometry": {"type": "Point", "coordinates": [_round(lon, decimals), _round(lat, decimals)]},
        "properties": dict(feature.get("properties", {})),
    }
    out["properties"].update({
        "precision": level,
        "precision_label": f"Reducida a {level}",
        "original_precision": current,
        "accuracy_meters": ACCURACY_METERS.get(level),
        "precision_reduced": True,
        "disclaimer": "Precisión reducida por política de privacidad; no representa una ubicación exacta",
    })
    return out


def pseudonymize_feature(feature: dict, salt: str = "ofh-local") -> dict:
    props = dict(feature.get("properties", {}))
    original_id = str(feature.get("id") or props.get("entity_id") or "")
    props["entity_id"] = _pseudonym(original_id, salt)
    if props.get("label"):
        props["label"] = _pseudonym(str(props["label"]), salt)
    if props.get("value"):
        props["value"] = _pseudonym(str(props["value"]), salt)
    for key in list(props):
        if key.startswith("attr_") and key not in {"attr_ciudad", "attr_pais", "attr_region"}:
            props.pop(key, None)
    props["pseudonymized"] = True
    out = dict(feature)
    out["id"] = props["entity_id"]
    out["properties"] = props
    return out


def export(case_id: int, *, max_precision: str = "city", pseudonymize: bool = False,
           salt: str = "ofh-local", limit: int = 5000) -> dict:
    collection = collect_locations(case_id)
    features = []
    for feature in collection.get("features", [])[:limit]:
        feature = reduce_feature(feature, max_precision)
        if pseudonymize:
            feature = pseudonymize_feature(feature, salt)
        features.append(feature)
    by_precision: dict[str, int] = {}
    for feature in features:
        key = feature["properties"].get("precision", "unknown")
        by_precision[key] = by_precision.get(key, 0) + 1
    return {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {
            "case_id": case_id,
            "count": len(features),
            "max_precision": max_precision,
            "pseudonymized": pseudonymize,
            "by_precision": by_precision,
            "accuracy_meters": {k: ACCURACY_METERS.get(k) for k in by_precision},
            "policy": [
                "La geolocalización por IP es aproximada y nunca equivale a la posición de una persona",
                "Las coordenadas reducidas son una transformación explícita y auditable",
                "La seudonimización no elimina la necesidad de una base legítima para el tratamiento",
            ],
        },
    }


def haversine_meters(a: tuple[float, float], b: tuple[float, float]) -> float:
    lon1, lat1 = a
    lon2, lat2 = b
    radius = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(min(1.0, math.sqrt(h)))


def compare_locations(case_id: int, a_id: str, b_id: str) -> dict:
    collection = collect_locations(case_id)
    by_id = {f["id"]: f for f in collection.get("features", [])}
    if a_id not in by_id or b_id not in by_id:
        raise KeyError("Localización no encontrada")
    a, b = by_id[a_id], by_id[b_id]
    distance = haversine_meters(tuple(a["geometry"]["coordinates"]), tuple(b["geometry"]["coordinates"]))
    pa = normalize_level(a["properties"].get("precision", "unknown"))
    pb = normalize_level(b["properties"].get("precision", "unknown"))
    tolerance = max(ACCURACY_METERS.get(pa) or 250000, ACCURACY_METERS.get(pb) or 250000)
    return {
        "a": a["id"],
        "b": b["id"],
        "distance_meters": round(distance, 1),
        "tolerance_meters": tolerance,
        "precision": [pa, pb],
        "compatible_within_tolerance": distance <= tolerance,
        "interpretation": (
            "Dentro de la tolerancia de las precisiones declaradas; no prueba co-presencia física"
            if distance <= tolerance else
            "Fuera de la tolerancia declarada; puede indicar ubicaciones distintas o datos imprecisos"
        ),
    }


def location_layers(case_id: int) -> dict:
    collection = collect_locations(case_id)
    layers: dict[str, list[dict]] = {}
    for feature in collection.get("features", []):
        key = normalize_level(feature["properties"].get("precision", "unknown"))
        layers.setdefault(key, []).append(feature)
    return {
        "case_id": case_id,
        "layers": [
            {"name": name, "count": len(items), "accuracy_meters": ACCURACY_METERS.get(name),
             "features": items}
            for name, items in sorted(layers.items())
        ],
        "count": len(collection.get("features", [])),
    }


def sensitive_summary(case_id: int) -> dict:
    """Advierte de datos potencialmente sensibles sin exponerlos."""
    graph = db.graph(case_id)
    risky = []
    for entity in graph["entities"]:
        attrs = entity.get("attrs") or {}
        flags = []
        if entity["type"] in {"person", "phone", "email"}:
            flags.append("identificador_personal")
        if any(str(k).lower() in {"dirección", "direccion", "address"} and attrs.get(k) for k in attrs):
            flags.append("dirección")
        if entity["type"] == "image" and ("_lat" in attrs or "Latitud" in attrs):
            flags.append("geolocalización_exacta")
        if flags:
            risky.append({"entity_id": entity["id"], "type": entity["type"], "flags": flags})
    return {
        "case_id": case_id,
        "flagged": risky[:200],
        "count": len(risky),
        "recommendation": "Aplicar minimización, reducir precisión y revisar la base legítima antes de exportar",
    }
