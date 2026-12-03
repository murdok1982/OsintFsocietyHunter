"""Motor 07 — Cyber Threat Intelligence interoperable (STIX 2.1 / IOC / TLP).

- Normalización y validación de IOCs.
- Ciclo de vida (`active`, `expired`, `revoked`) y confianza explícita.
- Exportación/importación STIX 2.1 (Bundle + Indicator).
- Mapeo MITRE ATT&CK por etiquetas declaradas.
- Conector MISP opcional: sin endpoint/credenciales queda NOT_CONFIGURED, nunca simulado.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import time
import uuid
from typing import Any, Iterable
from urllib.parse import urlparse

from .db import db
from .intel_store import jdump, jload, log_audit, new_id, now, rows

TLP = {"CLEAR", "GREEN", "AMBER", "AMBER+STRICT", "RED"}
HASH_LENGTHS = {32: "md5", 40: "sha1", 64: "sha256", 96: "sha384", 128: "sha512"}
_DOMAIN = re.compile(r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$", re.I)
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
_HEX = re.compile(r"^[a-f0-9]+$", re.I)

STIX_NAMESPACE = uuid.UUID("2f8b1d9a-7ec1-5be0-9df2-4a7c1e6b3f10")


def normalize_ioc(value: str, kind: str | None = None) -> dict:
    raw = (value or "").strip()
    if not raw or len(raw) > 2048:
        raise ValueError("IOC vacío o demasiado largo")
    detected = kind or _detect(raw)
    if detected == "ip":
        try:
            ip = ipaddress.ip_address(raw)
        except ValueError as exc:
            raise ValueError("IP no válida") from exc
        return {"type": "ipv4-addr" if ip.version == 4 else "ipv6-addr", "value": str(ip)}
    if detected == "domain":
        domain = raw.lower().rstrip(".")
        if not _DOMAIN.match(domain):
            raise ValueError("Dominio no válido")
        return {"type": "domain-name", "value": domain}
    if detected == "url":
        parsed = urlparse(raw)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
            raise ValueError("URL no válida")
        return {"type": "url", "value": raw}
    if detected == "email":
        if not _EMAIL.match(raw):
            raise ValueError("Email no válido")
        return {"type": "email-addr", "value": raw.lower()}
    if detected == "hash":
        digest = raw.lower()
        if not _HEX.match(digest) or len(digest) not in HASH_LENGTHS:
            raise ValueError("Hash no válido")
        return {"type": "file", "value": digest, "hash_algorithm": HASH_LENGTHS[len(digest)]}
    raise ValueError("Tipo de IOC no soportado")


def _detect(raw: str) -> str:
    if raw.startswith(("http://", "https://")):
        return "url"
    try:
        ipaddress.ip_address(raw)
        return "ip"
    except ValueError:
        pass
    if _EMAIL.match(raw):
        return "email"
    if _HEX.match(raw) and len(raw) in HASH_LENGTHS:
        return "hash"
    if _DOMAIN.match(raw):
        return "domain"
    return "unknown"


def stix_pattern(ioc_type: str, value: str) -> str:
    mapping = {
        "ipv4-addr": "ipv4-addr:value",
        "ipv6-addr": "ipv6-addr:value",
        "domain-name": "domain-name:value",
        "url": "url:value",
        "email-addr": "email-addr:value",
        "file": "file:hashes.'SHA-256'",
    }
    prop = mapping.get(ioc_type, "artifact:payload_bin")
    escaped = value.replace("\\", "\\\\").replace("'", "\\'")
    return f"[{prop} = '{escaped}']"


def _stix_id(kind: str, *parts: str) -> str:
    return f"{kind}--{uuid.uuid5(STIX_NAMESPACE, ':'.join(parts))}"


def upsert_indicator(
    case_id: int,
    value: str,
    *,
    kind: str | None = None,
    tlp: str = "AMBER",
    confidence: float = 0.5,
    valid_from: float | None = None,
    valid_until: float | None = None,
    sources: Iterable[str] | None = None,
    labels: Iterable[str] | None = None,
    meta: dict | None = None,
) -> dict:
    ioc = normalize_ioc(value, kind)
    tlp = (tlp or "AMBER").upper()
    if tlp not in TLP:
        raise ValueError("TLP no válido")
    record = {
        "id": new_id(),
        "case_id": case_id,
        "type": ioc["type"],
        "value": ioc["value"],
        "tlp": tlp,
        "confidence": max(0.0, min(1.0, float(confidence))),
        "valid_from": valid_from or now(),
        "valid_until": valid_until,
        "first_seen": now(),
        "last_seen": now(),
        "sources": list(dict.fromkeys(sources or [])),
        "labels": list(dict.fromkeys(labels or [])),
        "meta": meta or {},
        "created": now(),
    }

    def op():
        db.conn.execute(
            "INSERT INTO cti_indicators(id, case_id, type, value, tlp, confidence, valid_from, valid_until, "
            "first_seen, last_seen, sources, labels, meta, created) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(case_id, type, value) DO UPDATE SET tlp=excluded.tlp, "
            "confidence=MAX(cti_indicators.confidence, excluded.confidence), last_seen=excluded.last_seen, "
            "sources=excluded.sources, labels=excluded.labels, meta=excluded.meta, "
            "valid_until=excluded.valid_until",
            (record["id"], case_id, record["type"], record["value"], record["tlp"], record["confidence"],
             record["valid_from"], record["valid_until"], record["first_seen"], record["last_seen"],
             jdump(record["sources"]), jdump(record["labels"]), jdump(record["meta"]), record["created"]),
        )

    with db.lock:
        op()
        db._commit()
    return record


def list_indicators(case_id: int, *, kind: str | None = None, lifecycle: str | None = None) -> list[dict]:
    sql = "SELECT * FROM cti_indicators WHERE case_id=?"
    params: list[Any] = [case_id]
    if kind:
        sql += " AND type=?"
        params.append(kind)
    sql += " ORDER BY last_seen DESC LIMIT 2000"
    with db.lock:
        items = rows(db.conn, sql, params)
    ts = now()
    for item in items:
        item["sources"] = jload(item.get("sources"), [])
        item["labels"] = jload(item.get("labels"), [])
        item["meta"] = jload(item.get("meta"), {})
        if item.get("meta", {}).get("revoked"):
            state = "revoked"
        elif item.get("valid_until") and item["valid_until"] < ts:
            state = "expired"
        else:
            state = "active"
        item["lifecycle"] = state
    if lifecycle:
        items = [i for i in items if i["lifecycle"] == lifecycle]
    return items


def to_stix(case_id: int, *, include_indicators: bool = True) -> dict:
    objects: list[dict] = []
    indicators = list_indicators(case_id)
    if include_indicators:
        for item in indicators:
            if item["lifecycle"] == "revoked":
                continue
            created = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(item["created"]))
            objects.append({
                "type": "indicator",
                "spec_version": "2.1",
                "id": _stix_id("indicator", str(case_id), item["type"], item["value"]),
                "created": created,
                "modified": created,
                "name": item["value"],
                "description": f"IOC {item['type']} recopilado en el caso {case_id}",
                "indicator_types": ["malicious-activity"] if "malicious" in item["labels"] else ["unknown"],
                "pattern": stix_pattern(item["type"], item["value"]),
                "pattern_type": "stix",
                "valid_from": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(item["valid_from"] or item["created"])),
                **({"valid_until": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(item["valid_until"]))}
                   if item.get("valid_until") else {}),
                "confidence": int(round(item["confidence"] * 100)),
                "labels": item["labels"],
                "object_marking_refs": [f"marking-definition--{tlp_uuid(item['tlp'])}"],
                "x_tlp": item["tlp"],
                "external_references": [{"source_name": s} for s in item["sources"]],
            })
    return {
        "type": "bundle",
        "id": _stix_id("bundle", str(case_id), str(now())),
        "spec_version": "2.1",
        "objects": objects,
    }


def tlp_uuid(level: str) -> str:
    level = (level or "AMBER").upper()
    # UUIDs de marking-definition de STIX para TLP (documentados por OASIS).
    known = {
        "CLEAR": "613f2e26-407d-48c7-9eca-b8e91df99dc9",
        "GREEN": "34098fce-860f-48ae-8e50-ebd3cc5e41da",
        "AMBER": "f88d31f6-486f-44da-b317-01333bde0b82",
        "AMBER+STRICT": "82693e11-b9bc-46a4-8167-8b1a6d0b0d87",
        "RED": "5e57c739-391a-4eb3-b6be-7d15ca92d5ed",
    }
    return known.get(level, known["AMBER"])


def from_stix(bundle: Any, case_id: int) -> dict:
    if not isinstance(bundle, dict) or bundle.get("type") != "bundle":
        raise ValueError("El documento no es un STIX Bundle")
    if bundle.get("spec_version") not in (None, "2.1"):
        raise ValueError("Solo se soporta STIX 2.1")
    imported = 0
    skipped = 0
    errors: list[str] = []
    for obj in bundle.get("objects") or []:
        if not isinstance(obj, dict) or obj.get("type") != "indicator":
            continue
        pattern = obj.get("pattern") or ""
        value = _value_from_pattern(pattern)
        if not value:
            skipped += 1
            continue
        try:
            upsert_indicator(
                case_id,
                value,
                tlp=obj.get("x_tlp") or _tlp_from_marking(obj),
                confidence=min(1.0, max(0.0, float(obj.get("confidence", 50)) / 100)),
                labels=obj.get("labels") or [],
                sources=[ref.get("source_name", "stix") for ref in obj.get("external_references", [])
                         if isinstance(ref, dict)],
                meta={"stix_id": obj.get("id")},
            )
            imported += 1
        except ValueError as exc:
            skipped += 1
            errors.append(str(exc))
    return {"imported": imported, "skipped": skipped, "errors": errors[:20]}


def _value_from_pattern(pattern: str) -> str | None:
    match = re.search(r"=\s*'((?:[^'\\]|\\.)*)'", pattern)
    if not match:
        return None
    return match.group(1).replace("\\'", "'").replace("\\\\", "\\")


def _tlp_from_marking(obj: dict) -> str:
    refs = " ".join(str(x) for x in obj.get("object_marking_refs") or [])
    for level in ("AMBER+STRICT", "RED", "AMBER", "GREEN", "CLEAR"):
        if tlp_uuid(level) in refs:
            return level
    return "AMBER"


def mitre_mapping(labels: Iterable[str]) -> list[dict]:
    mapping = {
        "phishing": {"technique": "T1566", "tactic": "Initial Access"},
        "credential": {"technique": "T1078", "tactic": "Defense Evasion"},
        "c2": {"technique": "T1071", "tactic": "Command and Control"},
        "exfiltration": {"technique": "T1041", "tactic": "Exfiltration"},
        "ransomware": {"technique": "T1486", "tactic": "Impact"},
        "scanning": {"technique": "T1595", "tactic": "Reconnaissance"},
    }
    found = []
    for label in labels:
        key = str(label).lower()
        for needle, value in mapping.items():
            if needle in key:
                found.append({"label": label, **value})
    return found


def misp_payload(case_id: int) -> dict:
    """Atributos MISP exportables; no se envía nada sin configuración explícita."""
    mapping = {
        "ipv4-addr": "ip-src",
        "ipv6-addr": "ip-src",
        "domain-name": "domain",
        "url": "url",
        "email-addr": "email-src",
        "file": "sha256",
    }
    attributes = []
    for item in list_indicators(case_id):
        if item["lifecycle"] != "active":
            continue
        attributes.append({
            "type": mapping.get(item["type"], "text"),
            "value": item["value"],
            "category": "Network activity" if item["type"] != "file" else "Payload delivery",
            "to_ids": True,
            "comment": f"OsintFsocietyHunter case {case_id}; TLP:{item['tlp']}",
            "distribution": "0" if item["tlp"] in {"RED", "AMBER+STRICT"} else "1",
            "Tag": [{"name": f"tlp:{item['tlp'].lower()}"}, *({"name": label} for label in item["labels"])],
        })
    return {
        "Event": {
            "info": f"OsintFsocietyHunter export — case {case_id}",
            "distribution": "0",
            "threat_level_id": "3",
            "analysis": "1",
            "Attribute": attributes,
        }
    }


def misp_status() -> dict:
    return {
        "status": "NOT_CONFIGURED",
        "reason": "El conector MISP requiere endpoint y credenciales configuradas explícitamente por el analista",
        "note": "La exportación de payload MISP funciona sin conexión",
    }


def summary(case_id: int) -> dict:
    items = list_indicators(case_id)
    by_type: dict[str, int] = {}
    by_lifecycle: dict[str, int] = {}
    for item in items:
        by_type[item["type"]] = by_type.get(item["type"], 0) + 1
        by_lifecycle[item["lifecycle"]] = by_lifecycle.get(item["lifecycle"], 0) + 1
    return {
        "case_id": case_id,
        "total": len(items),
        "by_type": by_type,
        "by_lifecycle": by_lifecycle,
        "mitre": mitre_mapping([label for item in items for label in item["labels"]]),
        "misp": misp_status(),
        "note": "Un IOC es una observación de infraestructura, no una atribución",
    }
