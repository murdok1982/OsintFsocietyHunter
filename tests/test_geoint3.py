"""Tests GEOINT 3.0: precisión, reducción y seudonimización."""

from __future__ import annotations

from app import geoint3


def _case_with_points(client, auth, name):
    from tests.utils_v3 import add_entity, make_case

    case = make_case(client, auth, name)
    gps = add_entity(case["id"], "image", "photo.jpg", {
        "_lat": -33.4489, "_lon": -70.6693, "Precisión": "GPS", "Ciudad": "Santiago",
    })
    ip = add_entity(case["id"], "ip", "8.8.8.8", {"_lat": 37.4056, "_lon": -122.0775})
    return case, gps, ip


def test_export_reduces_precision_and_flags_ip(client, auth):
    case, gps, ip = _case_with_points(client, auth, "geoint")
    result = geoint3.export(case["id"], max_precision="city")
    assert result["type"] == "FeatureCollection"
    features = {f["id"]: f for f in result["features"]}
    assert len(features) == 2
    assert features[gps["id"]]["properties"]["precision"] == "city"
    assert features[gps["id"]]["properties"]["accuracy_meters"] == 5000
    assert features[ip["id"]]["properties"]["precision"] in {"city", "gps"}
    assert any("IP" in p for p in result["metadata"]["policy"])


def test_pseudonymize_removes_identity(client, auth):
    case, gps, _ = _case_with_points(client, auth, "geoint-pseudo")
    result = geoint3.export(case["id"], pseudonymize=True)
    feature = next(f for f in result["features"] if f["id"].startswith("anon-"))
    assert feature["properties"]["entity_id"].startswith("anon-")
    assert feature["properties"]["label"].startswith("anon-")
    assert feature["properties"]["pseudonymized"] is True


def test_compare_locations_is_tolerant_not_conclusive(client, auth):
    case, gps, ip = _case_with_points(client, auth, "geoint-compare")
    result = geoint3.compare_locations(case["id"], gps["id"], ip["id"])
    assert result["distance_meters"] > 0
    assert "no prueba co-presencia" in result["interpretation"] or "puede indicar" in result["interpretation"]


def test_layers_and_sensitive_summary(client, auth):
    case, gps, _ = _case_with_points(client, auth, "geoint-layers")
    layers = geoint3.location_layers(case["id"])
    assert layers["count"] == 2
    assert any(layer["name"] in {"gps", "city"} for layer in layers["layers"])
    sensitive = geoint3.sensitive_summary(case["id"])
    assert sensitive["count"] >= 1
    assert any("geolocalización_exacta" in item["flags"] for item in sensitive["flagged"])


def test_invalid_precision_rejected():
    try:
        geoint3.reduce_feature({"type": "Feature", "geometry": {"coordinates": [0, 0]},
                                "properties": {"precision": "gps"}}, "planet")
    except ValueError:
        return
    raise AssertionError("Precisión inválida aceptada")
