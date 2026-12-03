"""Motor 10 — Document Intelligence con aislamiento y límites.

El parser real vive en `app/doc_worker.py` y se ejecuta en un subproceso con
límites de CPU, memoria y tamaño de salida cuando el SO lo permite. Si el
subproceso falla, la plataforma devuelve un error controlado: no se degrada a
parsear en el proceso principal.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .config import ROOT
from .db import db
from .intel_store import jdump, new_id, now, rows
from .security import UploadRejected, sanitize_filename, validate_upload

WORKER_TIMEOUT = 25
MAX_DOCUMENT_BYTES = 40 * 1024 * 1024


def inspect_bytes(
    data: bytes,
    filename: str,
    *,
    timeout: float = WORKER_TIMEOUT,
    allow_ocr: bool = False,
) -> dict:
    """Inspecciona un documento en un subproceso aislado."""
    if not data:
        raise UploadRejected("Documento vacío")
    if len(data) > MAX_DOCUMENT_BYTES:
        raise UploadRejected("Documento demasiado grande")
    validate_upload(data, filename, kind="document", max_bytes=MAX_DOCUMENT_BYTES)
    safe_name = sanitize_filename(filename, "documento")
    with tempfile.TemporaryDirectory(prefix="ofh-doc-") as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / safe_name
        source.write_bytes(data)
        output = tmp_path / "result.json"
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "app.doc_worker", str(source), str(output)],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                timeout=timeout,
                check=False,
                preexec_fn=_preexec() if os.name == "posix" else None,
            )
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "error": f"El análisis excedió {timeout}s", "filename": safe_name}
        except OSError as exc:
            return {"status": "error", "error": f"No se pudo aislar el parser: {exc}", "filename": safe_name}
        if not output.exists():
            detail = (proc.stderr or b"")[:500].decode("utf-8", "replace")
            return {"status": "error", "error": "El worker no produjo resultado", "detail": detail,
                    "filename": safe_name}
        try:
            payload = json.loads(output.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return {"status": "error", "error": f"Resultado inválido: {exc}", "filename": safe_name}
        if not payload.get("ok"):
            return {"status": "rejected", "error": payload.get("error", "Documento rechazado"),
                    "filename": safe_name}
        result = payload.get("result") or {}
        result["filename"] = safe_name
        result["ocr"] = "NOT_CONFIGURED" if allow_ocr else "DISABLED"
        return {"status": "ok", **result}


def _preexec():
    if os.name != "posix":
        return None

    def limits() -> None:
        try:
            import resource

            resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
            resource.setrlimit(resource.RLIMIT_AS, (900 * 1024 * 1024, 900 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        except (ImportError, ValueError, OSError):
            pass

    return limits


def store_document(case_id: int, result: dict, *, entity_id: str | None = None) -> dict:
    record = {
        "id": new_id(),
        "case_id": case_id,
        "entity_id": entity_id,
        "filename": result.get("filename", "documento")[:300],
        "sha256": result.get("sha256", ""),
        "kind": result.get("kind", "unknown"),
        "size": int(result.get("size", 0)),
        "metadata": jdump(result.get("metadata") or {}),
        "extracted": (result.get("text") or "")[:500_000],
        "warnings": jdump([result[k] for k in ("warning", "error") if result.get(k)]),
        "created": now(),
    }

    def op():
        db.conn.execute(
            "INSERT INTO documents(id, case_id, entity_id, filename, sha256, kind, size, metadata, "
            "extracted, warnings, created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (record["id"], case_id, entity_id, record["filename"], record["sha256"], record["kind"],
             record["size"], record["metadata"], record["extracted"], record["warnings"], record["created"]),
        )

    with db.lock:
        op()
        db._commit()
    return {**record, "metadata": result.get("metadata") or {}, "warnings": json.loads(record["warnings"])}


def list_documents(case_id: int, limit: int = 100) -> list[dict]:
    with db.lock:
        items = rows(db.conn, "SELECT id, case_id, entity_id, filename, sha256, kind, size, metadata, "
                              "warnings, created FROM documents WHERE case_id=? ORDER BY created DESC LIMIT ?",
                     (case_id, min(limit, 500)))
    for item in items:
        item["metadata"] = json.loads(item.get("metadata") or "{}")
        item["warnings"] = json.loads(item.get("warnings") or "[]")
    return items


def duplicate_documents(case_id: int) -> list[dict]:
    with db.lock:
        return rows(db.conn, "SELECT sha256, COUNT(*) AS copies, GROUP_CONCAT(filename) AS files FROM documents "
                             "WHERE case_id=? GROUP BY sha256 HAVING copies > 1 ORDER BY copies DESC", (case_id,))
