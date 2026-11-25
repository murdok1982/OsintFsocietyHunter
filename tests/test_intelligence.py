def _entity(client, auth, case, value, etype, parent=None, rel=None, attrs=None):
    body = {"value": value, "type": etype, "attrs": attrs or {}}
    if parent:
        body["parent"] = parent
        body["rel"] = rel or "relacionado"
    response = client.post(f"/api/cases/{case['id']}/entities", json=body, headers=auth)
    assert response.status_code == 200, response.text
    return response.json()


def test_correlation_contract(client, auth, case):
    user_a = _entity(client, auth, case, "fsociety_alias", "username")
    _entity(client, auth, case, "fsociety.alias", "username")
    domain = _entity(client, auth, case, "fsociety.example", "domain")
    _entity(client, auth, case, "https://social.example/fsociety", "account", domain["id"], "alojada en",
            {"Plataforma": "Social", "Usuario": "fsociety"})
    _entity(client, auth, case, "https://other.example/fsociety", "account", domain["id"], "alojada en",
            {"Plataforma": "Other", "Usuario": "fsociety"})

    response = client.get(f"/api/cases/{case['id']}/intelligence")
    assert response.status_code == 200
    data = response.json()
    required = {"id", "src", "dst", "type", "method", "confidence", "explanation", "sources", "evidence", "status", "verification"}
    assert data["relations"]
    for relation in data["relations"]:
        assert required <= set(relation)
        assert 0.0 <= relation["confidence"] <= 1.0
        assert relation["status"] in ("candidate", "verified")
        assert relation["explanation"]
    assert any(r["type"] == "uses_alias" for r in data["relations"])
    assert any(r["type"] == "shares_infrastructure" for r in data["relations"])
    assert data["methodology"]["identity_policy"].startswith("Toda coincidencia")


def test_communities_centrality_anomalies(client, auth, case):
    root = _entity(client, auth, case, "hubuser", "username")
    for i in range(6):
        _entity(client, auth, case, f"https://hub{i}.example/u", "account", root["id"], "cuenta",
                {"Plataforma": f"P{i}", "Usuario": "hubuser"})
    data = client.get(f"/api/cases/{case['id']}/intelligence").json()
    assert data["summary"]["communities"] >= 1
    assert data["communities"]
    assert data["central_nodes"]
    assert data["central_nodes"][0]["centrality"] >= data["central_nodes"][-1]["centrality"]
    assert isinstance(data["anomalies"], list)
    # Ninguna identidad ha sido confirmada automáticamente.
    for entity in data["entities"]:
        assert entity["verification"] != "confirmada"


def test_hypotheses_have_support_and_contradiction(client, auth, case):
    root = _entity(client, auth, case, "hypothesisroot", "username")
    account = _entity(client, auth, case, "https://social.example/hypothesisroot", "account", root["id"], "cuenta",
                      {"Plataforma": "Social", "Usuario": "hypothesisroot", "_verdict": "descartada"})
    data = client.get(f"/api/cases/{case['id']}/intelligence").json()
    assert data["hypotheses"]
    assert any(h.get("contradictions") for h in data["hypotheses"])
    for hypothesis in data["hypotheses"]:
        assert "support" in hypothesis
        assert "contradictions" in hypothesis
        assert hypothesis["status"] == "candidate"
        assert hypothesis["verification"] == "unverified"
