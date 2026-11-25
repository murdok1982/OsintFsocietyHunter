"""Servicio de evidencias: cadena de custodia, integridad y exportación."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import time
import uuid
from typing import Any
from urllib.parse import urlparse

from .db import db
from .security import sanitize_text

ALLOWED_VERIFICATION = {"unverified", "verified", "disputed", "inferred"}
URL_KEYS = ("_avatar", "url", "URL", "Página del perfil", "Perfil", "Enlace")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _find_url(attrs: dict) -> str | None:
    for key in URL_KEYS:
        value = attrs.get(key)
        if isinstance(value, str) and value.startswith(("http://", "https://")):
            return value
    links = attrs.get("_links")
    if isinstance(links, list):
        for item in links:
            if isinstance(item, (list, tuple)) and len(item) == 2 and str(item[1]).startswith(("http://", "https://")):
                return str(item[1])
    return None


def _safe_url(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(str(url).strip())
    if parsed.scheme.lower() in ("http", "https") and parsed.netloc and not parsed.username and not parsed.password:
        return str(url).strip()[:2048]
    return None


def create_evidence(
    case_id: int,
    *,
    source: str,
    method: str,
    content: Any,
    entity_id: str | None = None,
    url: str | None = None,
    published_at: float | None = None,
    collected_at: float | None = None,
    transforms: list[str] | None = None,
    verification: str = "unverified",
    confidence: float = 0.5,
    notes: str = "",
) -> tuple[dict, bool]:
    """Crea una evidencia inmutable. El contenido se serializa de forma canónica."""
    if not db.get_case(case_id):
        raise ValueError("Caso no encontrado")
    if entity_id and not db.get_entity(case_id, entity_id):
        raise ValueError("Entidad no encontrada")
    if verification not in ALLOWED_VERIFICATION:
        verification = "unverified"

    snapshot = canonical_json(content)
    digest = sha256_text(snapshot)
    dedup = sha256_text(
        canonical_json([case_id, entity_id, sanitize_text(source, 200), sanitize_text(method, 100), digest])
    )
    version = db.evidence_version(
        case_id, entity_id, sanitize_text(source, 200), sanitize_text(method, 100)
    )
    record = {
        "id": str(uuid.uuid4()),
        "case_id": case_id,
        "entity_id": entity_id,
        "source": sanitize_text(source, 200) or "Desconocida",
        "method": sanitize_text(method, 100) or "desconocido",
        "url": _safe_url(url),
        "published_at": float(published_at) if published_at else None,
        "collected_at": float(collected_at or time.time()),
        "sha256": digest,
        "content": snapshot,
        "transforms": transforms or [],
        "verification": verification,
        "confidence": max(0.0, min(1.0, float(confidence))),
        "notes": sanitize_text(notes, 10000),
        "version": version,
        "dedup_key": dedup,
    }
    return db.insert_evidence(record)


def record_entity_finding(case_id: int, entity: dict, module_name: str, module_title: str,
                          confidence: float = 0.55) -> tuple[dict, bool] | None:
    """Snapshot automático de un hallazgo del motor. No lanza si el caso desapareció."""
    try:
        content = {
            "entity": {
                "id": entity.get("id"),
                "type": entity.get("type"),
                "value": entity.get("value"),
                "label": entity.get("label"),
                "attrs": entity.get("attrs") or {},
            },
            "module": module_name,
        }
        return create_evidence(
            case_id,
            source=module_title or module_name,
            method=f"module:{module_name}",
            content=content,
            entity_id=entity.get("id"),
            url=_find_url(entity.get("attrs") or {}),
            confidence=confidence,
            notes="Snapshot automático del hallazgo",
        )
    except (ValueError, KeyError):
        return None


def verify_evidence(evidence_id: str) -> dict:
    item = db.get_evidence(evidence_id)
    if not item:
        raise ValueError("Evidencia no encontrada")
    recomputed = sha256_text(item["content"])
    ok = recomputed == item["sha256"]
    if not ok:
        db.update_evidence_meta(evidence_id, verification="disputed", notes=(item.get("notes") or "")[:9900] + " [integridad alterada]")
    return {
        "id": evidence_id,
        "ok": ok,
        "stored": item["sha256"],
        "recomputed": recomputed,
        "verification": "verified" if ok else "disputed",
    }


def update_evidence(evidence_id: str, *, verification: str | None = None, confidence: float | None = None,
                    notes: str | None = None) -> dict:
    if verification is not None and verification not in ALLOWED_VERIFICATION:
        raise ValueError("Estado de verificación no válido")
    item = db.update_evidence_meta(evidence_id, verification=verification, confidence=confidence, notes=notes)
    if not item:
        raise ValueError("Evidencia no encontrada")
    return item


def export_evidence_csv(case_id: int) -> str:
    items = db.list_evidence(case_id, limit=1000)
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow([
        "id", "entity_id", "source", "method", "url", "published_at", "collected_at",
        "sha256", "verification", "confidence", "version", "notes",
    ])
    for item in items:
        writer.writerow([
            item["id"], item.get("entity_id") or "", item["source"], item["method"], item.get("url") or "",
            item.get("published_at") or "", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(item["collected_at"])),
            item["sha256"], item["verification"], item["confidence"], item["version"], item.get("notes") or "",
        ])
    return buffer.getvalue()


def evidence_summary(case_id: int) -> dict:
    stats = db.evidence_stats(case_id)
    items = db.list_evidence(case_id, limit=5)
    return {
        **stats,
        "recent": [
            {
                "id": i["id"], "source": i["source"], "method": i["method"],
                "entity_id": i.get("entity_id"), "verification": i["verification"],
                "confidence": i["confidence"], "collected_at": i["collected_at"],
            }
            for i in items
        ],
    }
