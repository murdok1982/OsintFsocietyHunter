"""Tests de privacidad, gobernanza y borrado verificable."""

from __future__ import annotations

from app import privacy


def test_policy_roundtrip(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "privacidad")
    policy = privacy.set_policy(case["id"], {
        "purpose": "Verificación de infraestructura pública",
        "legal_basis": "Interés legítimo documentado",
        "scope": "Dominios y certificados",
        "justification": "Investigación autorizada",
        "data_categories": ["dominio", "certificado"],
        "sensitivity": "elevated",
        "retention_days": 90,
        "restrictions": ["no exportar PII"],
        "review_status": "approved",
    })
    assert policy["configured"]
    assert policy["sensitivity"] == "elevated"
    assert policy["retention_days"] == 90
    assert privacy.retention_status(case["id"])["expired"] is False


def test_invalid_policy_rejected(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "privacidad-invalid")
    for payload in ({"sensitivity": "max"}, {"review_status": "auto"}, {"retention_days": 99999}):
        try:
            privacy.set_policy(case["id"], payload)
        except ValueError:
            continue
        raise AssertionError(f"Política inválida aceptada: {payload}")


def test_redaction_counts_and_removes_pii():
    text = "Contacto: alex@example.com, +56 9 1234 5678, RUT 12.345.678-9, IP 8.8.8.8"
    result = privacy.redact_text(text)
    assert result["total"] >= 4
    assert "alex@example.com" not in result["text"]
    assert "8.8.8.8" not in result["text"]
    assert set(result["replacements"]) >= {"email", "phone", "rut", "ip"}


def test_scan_and_minimize_export(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "privacidad-scan")
    add_evidence(case["id"], content={"contacto": "persona@example.com", "ip": "8.8.8.8"})
    scan = privacy.scan_pii(case["id"])
    assert scan["evidence_with_pii"] >= 1
    minimized = privacy.minimize_export(case["id"], redact=True, pseudonymize=True)
    assert minimized["redacted"] is True
    assert minimized["pseudonymized"] is True
    assert "persona@example.com" not in str(minimized["evidence"])


def test_delete_requires_confirmation_and_is_verified(client, auth):
    from tests.utils_v3 import add_entity, add_evidence, make_case

    case = make_case(client, auth, "privacidad-delete")
    ent = add_entity(case["id"], "username", "delete_me")
    add_evidence(case["id"], entity_id=ent["id"], content={"x": 1})
    try:
        privacy.delete_case_data(case["id"], confirm="otro")
    except ValueError:
        pass
    else:
        raise AssertionError("Borrado sin confirmación aceptado")
    result = privacy.delete_case_data(case["id"], confirm=case["name"])
    assert result["verified"] is True
    assert result["after"]["evidence"] == 0
    assert result["before"]["evidence"] >= 1
