def _entity(client, auth, case, value, etype, attrs=None):
    response = client.post(
        f"/api/cases/{case['id']}/entities",
        json={"value": value, "type": etype, "attrs": attrs or {}},
        headers=auth,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_geojson_precision(client, auth, case):
    _entity(client, auth, case, "foto-gps", "image", {
        "_lat": 40.4168, "_lon": -3.7038, "Precisión": "GPS de la foto", "_fuentes": ["EXIF"],
    })
    _entity(client, auth, case, "8.8.4.4", "ip", {
        "Ciudad": "Mountain View", "País": "US", "_lat": 37.386, "_lon": -122.0838,
        "Precisión": "Geolocalización IP", "_fuentes": ["IP geo"],
    })
    response = client.get(f"/api/cases/{case['id']}/geoint")
    assert response.status_code == 200
    data = response.json()
    assert data["type"] == "FeatureCollection"
    assert data["features"]
    by_type = {f["properties"]["type"]: f for f in data["features"]}
    assert by_type["image"]["properties"]["precision"] == "exact"
    assert by_type["ip"]["properties"]["precision"] == "city"
    assert by_type["ip"]["properties"]["ip_geolocation_is_approximate"] is True
    assert "no representa la ubicación exacta" in by_type["ip"]["properties"]["disclaimer"]
    for feature in data["features"]:
        lon, lat = feature["geometry"]["coordinates"]
        assert -180 <= lon <= 180 and -90 <= lat <= 90

    exported = client.get(f"/api/cases/{case['id']}/geoint/export")
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("application/geo+json")
    assert "FeatureCollection" in exported.text


def test_timeline_date_provenance(client, auth, case):
    _entity(client, auth, case, "cuenta-cronologica", "username", {
        "Creada": "2019-05-04", "Primera publicación": "2020-01-02",
    })
    _entity(client, auth, case, "evento.example", "domain", {
        "Fecha de registro": "17/03/2018", "Fecha": "2021-11-30",
    })
    response = client.get(f"/api/cases/{case['id']}/timeline")
    assert response.status_code == 200
    data = response.json()
    assert data["events"]
    types = {event["date_type"] for event in data["events"]}
    assert {"published_at", "event_date", "collected_at"} <= types
    for event in data["events"]:
        assert event["provenance"]["field"]
        assert event["date_iso"]
        if event["date_type"] == "published_at":
            assert event["published_at"] is not None
            assert event["event_date"] is None
        if event["date_type"] == "event_date":
            assert event["event_date"] is not None
            assert event["published_at"] is None
    assert data["summary"]["by_year"]

    csv_export = client.get(f"/api/cases/{case['id']}/timeline/export")
    assert csv_export.status_code == 200
    assert "date_type" in csv_export.text
    assert "event_date" in csv_export.text
    json_export = client.get(f"/api/cases/{case['id']}/timeline/export?format=json")
    assert json_export.status_code == 200
    assert json_export.json()["events"]
