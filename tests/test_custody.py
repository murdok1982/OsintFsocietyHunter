"""Tests de cadena de custodia: checkpoints, firmas, anotaciones y paquete."""

from __future__ import annotations

from app import custody
from app.db import db


def test_checkpoint_chain_and_signature(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "custodia")
    add_evidence(case["id"], content={"fact": "uno"})
    add_evidence(case["id"], content={"fact": "dos"}, method="other")
    first = custody.create_checkpoint(case["id"])
    second = custody.create_checkpoint(case["id"])
    assert first["seq"] == 1
    assert second["prev_hash"] == first["root_hash"]
    assert first["alg"] in {"ed25519", "hmac-sha256"}
    verification = custody.verify_checkpoint(case["id"], second["id"])
    assert verification["root_hash_ok"]
    assert verification["chain_ok"]
    assert verification["signature_ok"]
    chain = custody.verify_chain(case["id"])
    assert chain["ok"]
    assert chain["count"] == 2


def test_tamper_detected(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "custodia-tamper")
    ev = add_evidence(case["id"], content={"fact": "original"})
    checkpoint = custody.create_checkpoint(case["id"])
    with db.lock:
        db.conn.execute("UPDATE evidence SET content=? WHERE id=?",
                        ('{"fact":"alterado"}', ev["id"]))
        db.conn.commit()
    verification = custody.verify_checkpoint(case["id"], checkpoint["id"])
    assert verification["tampered_since_checkpoint"] is True
    assert verification["evidence_unchanged_since_checkpoint"] is False


def test_annotations_do_not_mutate_original(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "custodia-anotaciones")
    ev = add_evidence(case["id"], content={"fact": "inmutable"})
    before = db.get_evidence(ev["id"])
    custody.annotate(ev["id"], author="analista", note="Revisado; hipótesis pendiente")
    after = db.get_evidence(ev["id"])
    assert before["content"] == after["content"]
    assert before["sha256"] == after["sha256"]
    annotations = custody.list_annotations(ev["id"])
    assert len(annotations) == 1
    assert annotations[0]["note"].startswith("Revisado")


def test_export_package_includes_manifest_not_private_key(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "custodia-paquete")
    add_evidence(case["id"], content={"fact": "paquete"})
    custody.create_checkpoint(case["id"])
    package = custody.export_package(case["id"])
    assert package["format"] == "ofh-evidence-package/3.0"
    assert package["root_hash"]
    assert package["private_key_included"] is False
    assert package["evidence"]
    assert package["verification"]["steps"]
    assert "no prueba" in package["verification"]["warning"]


def test_access_log(client, auth):
    from tests.utils_v3 import add_evidence, make_case

    case = make_case(client, auth, "custodia-acceso")
    ev = add_evidence(case["id"], content={"fact": "acceso"})
    custody.log_access(ev["id"], actor="analista", action="read")
    logs = custody.access_log(case["id"])
    assert any(log["action"] == "read" for log in logs)


def test_verify_missing_checkpoint(client, auth):
    from tests.utils_v3 import make_case

    case = make_case(client, auth, "custodia-vacio")
    try:
        custody.verify_checkpoint(case["id"])
    except KeyError:
        return
    raise AssertionError("Checkpoint inexistente aceptado")
