"""GEOINT: normalización de localizaciones, precisión y exportación GeoJSON."""

from __future__ import annotations

import math
import time

from .db import db

PRECISION_LABELS = {
    "exact": "GPS / coordenada exacta",
    "street": "nivel calle",
    "city": "nivel ciudad (aproximado)",
    "region": "nivel región",
    "approximate": "aproximado",
    "unknown": "sin precisión declarada",
}

LAT_KEYS = ("_lat", "lat", "Latitud", "latitude")
LON_KEYS = ("_lon", "_lng", "lon", "lng", "Longitud", "longitude")


def _coord(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _extract_pair(attrs: dict) -> tuple[float, float] | None:
    for lat_key in LAT_KEYS:
        if lat_key not in attrs:
            continue
        for lon_key in LON_KEYS:
            if lon_key in attrs:
                lat, lon = _coord(attrs.get(lat_key)), _coord(attrs.get(lon_key))
                if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
                    return lat, lon
    raw = attrs.get("Coordenadas") or attrs.get("coordinates")
    if isinstance(raw, str) and "," in raw:
        parts = [p.strip() for p in raw.split(",")[:2]]
        if len(parts) == 2:
            lat, lon = _coord(parts[0]), _coord(parts[1])
            if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
                return lat, lon
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        # GeoJSON usa [lon, lat]
        lat, lon = _coord(raw[1]), _coord(raw[0])
        if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    return None


def _precision(entity: dict, attrs: dict) -> str:
    declared = str(attrs.get("Precisión") or attrs.get("precision") or "").lower()
    if "gps" in declared or "exact" in declared:
        return "exact"
    if "calle" in declared or "street" in declared:
        return "street"
    if "ciudad" in declared or "city" in declared:
        return "city"
    if "región" in declared or "region" in declared:
        return "region"
    if entity["type"] == "ip":
        # La geolocalización de IP es de ciudad/proveedor, nunca la ubicación de una persona.
        return "city"
    if entity["type"] in ("image", "location") and ("_lat" in attrs or "Latitud" in attrs):
        return "exact"
    return "unknown"


def _source(entity: dict, attrs: dict) -> str:
    fuentes = attrs.get("_fuentes")
    if isinstance(fuentes, list) and fuentes:
        return ", ".join(str(x) for x in fuentes[:3])
    return entity["type"]


def collect_locations(case_id: int) -> dict:
    graph = db.graph(case_id)
    features = []
    skipped = 0
    for entity in graph["entities"]:
        attrs = entity.get("attrs") or {}
        pair = _extract_pair(attrs)
        if not pair:
            continue
        lat, lon = pair
        precision = _precision(entity, attrs)
        props = {
            "entity_id": entity["id"],
            "label": entity.get("label") or entity["value"],
            "type": entity["type"],
            "value": entity["value"],
            "precision": precision,
            "precision_label": PRECISION_LABELS.get(precision, precision),
            "source": _source(entity, attrs),
            "provenance": attrs.get("Verificación") or attrs.get("Origen") or _source(entity, attrs),
            "confidence": 0.95 if precision == "exact" else 0.7 if precision == "street" else 0.5,
            "collected_at": entity.get("created") or time.time(),
            "ip_geolocation_is_approximate": entity["type"] == "ip",
            "disclaimer": (
                "La geolocalización de una IP es aproximada (ciudad/proveedor) y no representa la ubicación exacta de una persona."
                if entity["type"] == "ip" else ""
            ),
        }
        for key in ("Ciudad", "País", "Región", "ISP", "Organización", "Dirección", "Precisión"):
            if attrs.get(key):
                detail_key = key.lower().replace("í", "i").replace("ó", "o").replace("á", "a")
                props[f"attr_{detail_key}"] = attrs[key]
        features.append({
            "type": "Feature",
            "id": entity["id"],
            "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
            "properties": props,
        })
        if len(features) >= 5000:
            skipped = max(0, len(graph["entities"]) - len(features))
            break

    by_precision: dict[str, int] = {}
    for feature in features:
        key = feature["properties"]["precision"]
        by_precision[key] = by_precision.get(key, 0) + 1
    lats = [f["geometry"]["coordinates"][1] for f in features]
    lons = [f["geometry"]["coordinates"][0] for f in features]
    bbox = [min(lons), min(lats), max(lons), max(lats)] if features else None
    return {
        "type": "FeatureCollection",
        "features": features,
        "bbox": bbox,
        "metadata": {
            "case_id": case_id,
            "generated_at": time.time(),
            "count": len(features),
            "skipped": skipped,
            "by_precision": by_precision,
            "precision_labels": PRECISION_LABELS,
            "policy": "Las coordenadas de IP son aproximadas; no se presentan como ubicación de una persona.",
        },
    }


def geojson_for_case(case_id: int) -> dict:
    return collect_locations(case_id)
