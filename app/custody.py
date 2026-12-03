"""Motor 11 — Evidence & Chain of Custody.

- La evidencia original no se sobrescribe.
- Las anotaciones son append-only en una tabla separada.
- Los checkpoints encadenan manifiestos y se firman con una clave local
  guardada fuera de la base de datos (`DATA_DIR/keys`).
- SHA-256 aislado no se presenta como prueba de autoría; la firma se etiqueta
  con su algoritmo real (Ed25519 o HMAC-SHA256).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import threading
from pathlib import Path

from .config import DATA_DIR
from .db import db
from .evidence import canonical_json, sha256_text
from .intel_store import jdump, jload, log_audit, new_id, now, rows

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    CRYPTO_AVAILABLE = True
except ImportError:  # pragma: no cover
    CRYPTO_AVAILABLE = False

KEYS_DIR = Path(os.environ.get("OSINT_KEYS_DIR") or (DATA_DIR / "keys"))
PRIVATE_KEY_FILE = KEYS_DIR / "custody_ed25519.pem"
HMAC_KEY_FILE = KEYS_DIR / "custody_hmac.key"
_LOCK = threading.RLock()


def _ensure_dir() -> None:
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(KEYS_DIR, 0o700)
    except OSError:
        pass


def _generate_keypair():
    _ensure_dir()
    private = Ed25519PrivateKey.generate()
    pem = private.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    PRIVATE_KEY_FILE.write_bytes(pem)
    try:
        os.chmod(PRIVATE_KEY_FILE, 0o600)
    except OSError:
        pass
    return private


def _load_private():
    _ensure_dir()
    if PRIVATE_KEY_FILE.exists():
        data = PRIVATE_KEY_FILE.read_bytes()
        return serialization.load_pem_private_key(data, password=None)
    return _generate_keypair()


def _hmac_key() -> bytes:
    _ensure_dir()
    if HMAC_KEY_FILE.exists():
        return HMAC_KEY_FILE.read_bytes()
    key = os.urandom(32)
    HMAC_KEY_FILE.write_bytes(key)
    try:
        os.chmod(HMAC_KEY_FILE, 0o600)
    except OSError:
        pass
    return key


def signing_status() -> dict:
    return {
        "algorithm": "ed25519" if CRYPTO_AVAILABLE else "hmac-sha256",
        "state": "available" if CRYPTO_AVAILABLE else "degraded",
        "private_key_location": str(KEYS_DIR),
        "note": (
            "Ed25519 permite verificar con clave pública; la clave privada no se guarda en la base de datos"
            if CRYPTO_AVAILABLE else
            "HMAC-SHA256 es simétrico: verifica integridad, no proporciona no-repudio"
        ),
    }


def _sign(message: bytes) -> dict:
    with _LOCK:
        if CRYPTO_AVAILABLE:
            private = _load_private()
            signature = private.sign(message)
            public = private.public_key().public_bytes(
                encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
            )
            key_id = hashlib.sha256(public).hexdigest()[:16]
            return {
                "alg": "ed25519",
                "signature": base64.b64encode(signature).decode("ascii"),
                "public_key": base64.b64encode(public).decode("ascii"),
                "key_id": key_id,
            }
        import hmac

        signature = hmac.new(_hmac_key(), message, hashlib.sha256).digest()
        return {
            "alg": "hmac-sha256",
            "signature": base64.b64encode(signature).decode("ascii"),
            "public_key": "",
            "key_id": "local-hmac",
        }


def verify_signature(message: bytes, *, alg: str, signature: str, public_key: str = "") -> bool:
    try:
        raw = base64.b64decode(signature.encode("ascii"), validate=True)
    except (ValueError, TypeError):
        return False
    if alg == "ed25519" and CRYPTO_AVAILABLE and public_key:
        try:
            pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key, validate=True))
            pub.verify(raw, message)
            return True
        except Exception:  # noqa: BLE001
            return False
    if alg == "hmac-sha256":
        import hmac

        with _LOCK:
            expected = hmac.new(_hmac_key(), message, hashlib.sha256).digest()
        return hmac.compare_digest(expected, raw)
    return False


def _manifest(case_id: int) -> list[list]:
    with db.lock:
        items = rows(db.conn, "SELECT id, sha256, version, collected_at, content FROM evidence "
                              "WHERE case_id=? ORDER BY id", (case_id,))
    manifest = []
    for i in items:
        # El manifiesto se vincula al contenido real, no a un campo que podría haberse
        # reescrito junto con el contenido.
        actual = sha256_text(i["content"] or "")
        manifest.append([i["id"], actual, int(i["version"] or 1), round(float(i["collected_at"]), 3)])
    return manifest


def create_checkpoint(case_id: int, *, actor: str = "local-analyst") -> dict:
    if not db.get_case(case_id):
        raise ValueError("Caso no encontrado")
    with db.lock:
        last = db.conn.execute("SELECT seq, root_hash FROM evidence_checkpoints WHERE case_id=? "
                               "ORDER BY seq DESC LIMIT 1", (case_id,)).fetchone()
    seq = (int(last["seq"]) + 1) if last else 1
    prev_hash = last["root_hash"] if last else "GENESIS"
    manifest = _manifest(case_id)
    canonical = canonical_json(manifest)
    root = sha256_text(canonical)
    message = f"{case_id}:{seq}:{prev_hash}:{root}".encode("utf-8")
    signed = _sign(message)
    record = {
        "id": new_id(),
        "case_id": case_id,
        "seq": seq,
        "root_hash": root,
        "prev_hash": prev_hash,
        "manifest": canonical,
        "signature": signed["signature"],
        "alg": signed["alg"],
        "key_id": signed["key_id"],
        "public_key": signed["public_key"],
        "created": now(),
        "evidence_count": len(manifest),
        "actor": actor,
    }

    def op():
        db.conn.execute(
            "INSERT INTO evidence_checkpoints(id, case_id, seq, root_hash, prev_hash, manifest, signature, "
            "alg, key_id, public_key, created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (record["id"], case_id, seq, root, prev_hash, canonical, signed["signature"], signed["alg"],
             signed["key_id"], signed["public_key"], record["created"]),
        )
        log_audit(db.conn, case_id=case_id, actor=actor, action="custody.checkpoint.created",
                  target=record["id"], detail={"seq": seq, "root_hash": root, "alg": signed["alg"]})

    with db.lock:
        op()
        db._commit()
    return record


def list_checkpoints(case_id: int) -> list[dict]:
    with db.lock:
        items = rows(db.conn, "SELECT id, case_id, seq, root_hash, prev_hash, alg, key_id, public_key, created "
                              "FROM evidence_checkpoints WHERE case_id=? ORDER BY seq", (case_id,))
    return items


def verify_checkpoint(case_id: int, checkpoint_id: str | None = None) -> dict:
    with db.lock:
        if checkpoint_id:
            row = db.conn.execute("SELECT * FROM evidence_checkpoints WHERE case_id=? AND id=?",
                                  (case_id, checkpoint_id)).fetchone()
        else:
            row = db.conn.execute("SELECT * FROM evidence_checkpoints WHERE case_id=? ORDER BY seq DESC LIMIT 1",
                                  (case_id,)).fetchone()
    if not row:
        raise KeyError("Checkpoint no encontrado")
    item = dict(row)
    manifest = json.loads(item["manifest"])
    recomputed_root = sha256_text(canonical_json(manifest))
    message = f"{case_id}:{item['seq']}:{item['prev_hash']}:{item['root_hash']}".encode("utf-8")
    signature_ok = verify_signature(message, alg=item["alg"], signature=item["signature"],
                                    public_key=item.get("public_key") or "")
    chain_ok = True
    if item["seq"] > 1:
        with db.lock:
            previous = db.conn.execute("SELECT root_hash FROM evidence_checkpoints WHERE case_id=? AND seq=?",
                                       (case_id, item["seq"] - 1)).fetchone()
        chain_ok = bool(previous and previous["root_hash"] == item["prev_hash"])
    current_manifest = _manifest(case_id)
    current_root = sha256_text(canonical_json(current_manifest))
    evidence_unchanged = current_root == item["root_hash"]
    return {
        "checkpoint": item["id"],
        "seq": item["seq"],
        "root_hash_ok": recomputed_root == item["root_hash"],
        "signature_ok": signature_ok,
        "chain_ok": chain_ok,
        "evidence_unchanged_since_checkpoint": evidence_unchanged,
        "tampered_since_checkpoint": not evidence_unchanged,
        "algorithm": item["alg"],
        "evidence_count": len(manifest),
        "ok": recomputed_root == item["root_hash"] and signature_ok and chain_ok,
        "note": (
            "La firma acredita integridad desde el checkpoint; no acredita la veracidad de la fuente"
            if signature_ok else "Firma no verificada: el checkpoint no debe considerarse válido"
        ),
    }


def verify_chain(case_id: int) -> dict:
    items = list_checkpoints(case_id)
    results = []
    previous = "GENESIS"
    for item in items:
        with db.lock:
            full = db.conn.execute("SELECT * FROM evidence_checkpoints WHERE id=?", (item["id"],)).fetchone()
        record = dict(full)
        root_ok = sha256_text(canonical_json(json.loads(record["manifest"]))) == record["root_hash"]
        message = f"{case_id}:{record['seq']}:{record['prev_hash']}:{record['root_hash']}".encode("utf-8")
        sig_ok = verify_signature(message, alg=record["alg"], signature=record["signature"],
                                  public_key=record.get("public_key") or "")
        link_ok = record["prev_hash"] == previous
        results.append({"id": record["id"], "seq": record["seq"], "root_ok": root_ok,
                        "signature_ok": sig_ok, "link_ok": link_ok})
        previous = record["root_hash"]
    return {"case_id": case_id, "checkpoints": results, "ok": all(
        r["root_ok"] and r["signature_ok"] and r["link_ok"] for r in results) if results else False,
        "count": len(results)}


def annotate(evidence_id: str, *, author: str, note: str) -> dict:
    item = db.get_evidence(evidence_id)
    if not item:
        raise ValueError("Evidencia no encontrada")
    record = {"id": new_id(), "evidence_id": evidence_id, "case_id": item["case_id"],
              "author": author[:120], "note": note[:10000], "created": now()}

    def op():
        db.conn.execute(
            "INSERT INTO evidence_annotations(id, evidence_id, case_id, author, note, created) "
            "VALUES(?,?,?,?,?,?)",
            (record["id"], evidence_id, record["case_id"], record["author"], record["note"], record["created"]),
        )
        log_audit(db.conn, case_id=record["case_id"], actor=author, action="evidence.annotated",
                  target=evidence_id, detail={"annotation_id": record["id"]})

    with db.lock:
        op()
        db._commit()
    return record


def list_annotations(evidence_id: str) -> list[dict]:
    with db.lock:
        return rows(db.conn, "SELECT * FROM evidence_annotations WHERE evidence_id=? ORDER BY created",
                    (evidence_id,))


def log_access(evidence_id: str, *, actor: str, action: str, meta: dict | None = None,
               case_id: int | None = None) -> None:
    if evidence_id:
        item = db.get_evidence(evidence_id)
        case_id = item["case_id"] if item else case_id

    def op():
        db.conn.execute(
            "INSERT INTO evidence_access_log(case_id, evidence_id, actor, action, meta, created) "
            "VALUES(?,?,?,?,?,?)",
            (case_id, evidence_id, actor[:120], action[:60], jdump(meta or {}), now()),
        )

    with db.lock:
        op()
        db._commit()


def access_log(case_id: int, limit: int = 200) -> list[dict]:
    with db.lock:
        return rows(db.conn, "SELECT * FROM evidence_access_log WHERE case_id=? ORDER BY created DESC LIMIT ?",
                    (case_id, min(limit, 1000)))


def evidence_with_annotations(evidence_id: str, *, actor: str = "local-analyst") -> dict:
    item = db.get_evidence(evidence_id)
    if not item:
        raise ValueError("Evidencia no encontrada")
    log_access(evidence_id, actor=actor, action="read")
    return {**item, "annotations": list_annotations(evidence_id)}


def export_package(case_id: int, *, actor: str = "local-analyst") -> dict:
    case = db.get_case(case_id)
    if not case:
        raise ValueError("Caso no encontrado")
    with db.lock:
        evidence_items = rows(db.conn, "SELECT * FROM evidence WHERE case_id=? ORDER BY id", (case_id,))
        annotations = rows(db.conn, "SELECT * FROM evidence_annotations WHERE case_id=? ORDER BY created", (case_id,))
        checkpoints = rows(db.conn, "SELECT * FROM evidence_checkpoints WHERE case_id=? ORDER BY seq", (case_id,))
    manifest = _manifest(case_id)
    root = sha256_text(canonical_json(manifest))
    signed = _sign(root.encode("utf-8"))
    package = {
        "format": "ofh-evidence-package/3.0",
        "generated_at": now(),
        "case": {"id": case_id, "name": case["name"], "created": case.get("created")},
        "manifest": manifest,
        "root_hash": root,
        "signature": {**signed, "signed_root": root},
        "evidence": evidence_items,
        "annotations": annotations,
        "checkpoints": [{k: v for k, v in c.items() if k not in {"manifest"}} for c in checkpoints],
        "verification": {
            "steps": [
                "Ordenar el manifiesto por evidence id",
                "Serializar de forma canónica (JSON sort_keys, sin espacios)",
                "Calcular SHA-256 y comparar con root_hash",
                "Verificar la firma de root_hash con la clave pública incluida (Ed25519)",
                "Comprobar prev_hash de cada checkpoint",
            ],
            "warning": "Un hash correcto no prueba que la fuente original fuera veraz",
        },
        "private_key_included": False,
    }
    log_access("", actor=actor, action="export_package", meta={"case_id": case_id, "root_hash": root},
               case_id=case_id)
    with db.lock:
        log_audit(db.conn, case_id=case_id, actor=actor, action="custody.package.exported",
                  target=f"case:{case_id}", detail={"root_hash": root})
        db._commit()
    return package
