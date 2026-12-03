"""Motor 08 — Domain & Infrastructure Intelligence.

Toda consulta HTTP pasa por el Network Security Gateway. DNS y TLS se validan
contra la misma política de direcciones públicas. Los resultados se guardan como
snapshots con hash para comparar evolución.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import socket
import ssl
import time
from typing import Any

from .db import db
from .intel_store import jdump, jload, new_id, now, rows
from .netgate import gateway

try:
    import dns.asyncresolver  # type: ignore
    import dns.exception  # type: ignore
    import dns.rdatatype  # type: ignore
except ImportError:  # pragma: no cover
    dns = None


async def dns_records(domain: str) -> dict:
    domain = (domain or "").strip().lower().rstrip(".")
    if not domain or len(domain) > 253 or " " in domain:
        raise ValueError("Dominio no válido")
    record_types = ["A", "AAAA", "MX", "NS", "TXT", "CNAME"]
    out: dict[str, list[str]] = {}
    errors: list[str] = []
    if dns is not None:
        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = 5
        resolver.lifetime = 8
        for rtype in record_types:
            try:
                answer = await resolver.resolve(domain, rtype, raise_on_no_answer=False)
                values = []
                if answer.rrset is not None:
                    for item in answer.rrset:
                        values.append(item.to_text())
                out[rtype] = sorted(set(values))
            except (dns.exception.DNSException, OSError) as exc:
                out[rtype] = []
                errors.append(f"{rtype}: {type(exc).__name__}")
    else:  # pragma: no cover - fallback sin dnspython
        try:
            infos = await asyncio.get_running_loop().getaddrinfo(domain, None)
            out["A"] = sorted({i[4][0] for i in infos if i[0] == socket.AF_INET})
            out["AAAA"] = sorted({i[4][0] for i in infos if i[0] == socket.AF_INET6})
        except OSError as exc:
            errors.append(str(exc))
    return {
        "domain": domain,
        "records": out,
        "errors": errors,
        "checked_at": now(),
        "source": "dns",
        "note": "DNS observado en el momento de la consulta; puede cambiar",
    }


async def rdap(domain: str) -> dict:
    domain = (domain or "").strip().lower().rstrip(".")
    if not domain:
        raise ValueError("Dominio no válido")
    try:
        response = await gateway.fetch("GET", f"https://rdap.org/domain/{domain}", timeout=20,
                                       headers={"Accept": "application/rdap+json, application/json"})
    except Exception as exc:  # noqa: BLE001 - se devuelve estado, no se oculta el fallo
        return {"domain": domain, "status": "error", "error": str(exc)[:300], "source": "rdap"}
    if response.status != 200:
        return {"domain": domain, "status": "unavailable", "http_status": response.status, "source": "rdap"}
    try:
        data = response.json()
    except ValueError:
        return {"domain": domain, "status": "error", "error": "JSON inválido", "source": "rdap"}
    return {
        "domain": domain,
        "status": "ok",
        "handle": data.get("handle"),
        "ldhName": data.get("ldhName"),
        "events": data.get("events", []),
        "nameservers": [n.get("ldhName") for n in data.get("nameservers", []) if isinstance(n, dict)],
        "status_flags": data.get("status", []),
        "source": "rdap",
        "fetched_at": now(),
    }


async def certificate_transparency(domain: str, *, limit: int = 100) -> dict:
    domain = (domain or "").strip().lower().rstrip(".")
    if not domain:
        raise ValueError("Dominio no válido")
    try:
        response = await gateway.fetch(
            "GET", f"https://crt.sh/?q=%25.{domain}&output=json", timeout=40,
            headers={"Accept": "application/json"},
        )
    except Exception as exc:  # noqa: BLE001
        return {"domain": domain, "status": "error", "error": str(exc)[:300], "subdomains": []}
    if response.status != 200:
        return {"domain": domain, "status": "unavailable", "http_status": response.status, "subdomains": []}
    try:
        rows_data = response.json()
    except ValueError:
        return {"domain": domain, "status": "error", "error": "JSON inválido", "subdomains": []}
    names: set[str] = set()
    for item in rows_data if isinstance(rows_data, list) else []:
        for name in str(item.get("name_value", "")).splitlines():
            name = name.strip().lower().lstrip("*.")
            if name.endswith(domain):
                names.add(name)
    return {
        "domain": domain,
        "status": "ok",
        "subdomains": sorted(names)[:limit],
        "count": len(names),
        "source": "certificate-transparency",
        "note": "Subdominios vistos en certificados públicos; ausencia no implica inexistencia",
    }


async def tls_certificate(host: str, port: int = 443) -> dict:
    host = (host or "").strip().lower()
    try:
        _, _, _, addresses = await gateway.validate(f"https://{host}:{port}/")
    except Exception as exc:  # noqa: BLE001
        return {"host": host, "status": "blocked", "error": str(exc)[:300]}
    ctx = ssl.create_default_context()
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(addresses[0], port, ssl=ctx, server_hostname=host), timeout=10
        )
        cert = writer.get_extra_info("ssl_object").getpeercert()
        writer.close()
        try:
            await writer.wait_closed()
        except (ConnectionError, ssl.SSLError):
            pass
    except (OSError, ssl.SSLError, asyncio.TimeoutError) as exc:
        return {"host": host, "status": "error", "error": str(exc)[:300]}
    return {
        "host": host,
        "status": "ok",
        "subject": dict(x[0] for x in cert.get("subject", [])),
        "issuer": dict(x[0] for x in cert.get("issuer", [])),
        "not_before": cert.get("notBefore"),
        "not_after": cert.get("notAfter"),
        "san": [v for k, v in cert.get("subjectAltName", []) if k == "DNS"],
        "source": "tls",
    }


def save_snapshot(case_id: int, target: str, kind: str, payload: Any) -> dict:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    record = {"id": new_id(), "case_id": case_id, "target": target[:300], "kind": kind[:40],
              "payload": canonical, "sha256": digest, "created": now()}

    def op():
        db.conn.execute(
            "INSERT INTO infra_snapshots(id, case_id, target, kind, payload, sha256, created) "
            "VALUES(?,?,?,?,?,?,?)",
            (record["id"], case_id, record["target"], record["kind"], record["payload"], digest, record["created"]),
        )

    with db.lock:
        op()
        db._commit()
    return {**record, "payload": payload}


def snapshot_history(case_id: int, target: str | None = None, limit: int = 20) -> list[dict]:
    sql = "SELECT id, case_id, target, kind, sha256, created FROM infra_snapshots WHERE case_id=?"
    params: list[Any] = [case_id]
    if target:
        sql += " AND target=?"
        params.append(target)
    sql += " ORDER BY created DESC LIMIT ?"
    params.append(min(limit, 200))
    with db.lock:
        return rows(db.conn, sql, params)


def compare_snapshots(case_id: int, older_id: str, newer_id: str) -> dict:
    with db.lock:
        older = db.conn.execute("SELECT * FROM infra_snapshots WHERE case_id=? AND id=?",
                                (case_id, older_id)).fetchone()
        newer = db.conn.execute("SELECT * FROM infra_snapshots WHERE case_id=? AND id=?",
                                (case_id, newer_id)).fetchone()
    if not older or not newer:
        raise KeyError("Snapshot no encontrado")
    a, b = jload(older["payload"], {}), jload(newer["payload"], {})
    return {
        "target": older["target"],
        "older": {"id": older_id, "created": older["created"], "sha256": older["sha256"]},
        "newer": {"id": newer_id, "created": newer["created"], "sha256": newer["sha256"]},
        "changed": older["sha256"] != newer["sha256"],
        "older_payload": a,
        "newer_payload": b,
        "note": "La comparación muestra cambios observados, no su causa",
    }


def assess_risk(payload: dict) -> dict:
    """Heurística declarada: no es una probabilidad ni una atribución."""
    score = 0.0
    reasons = []
    records = payload.get("records") or {}
    if records.get("MX"):
        score += 0.1
        reasons.append("Registros MX presentes")
    if records.get("TXT"):
        score += 0.05
        reasons.append("Registros TXT presentes")
    if len(records.get("A") or []) > 5:
        score += 0.1
        reasons.append("Múltiples direcciones A")
    return {
        "score": round(min(1.0, score), 3),
        "kind": "heuristic",
        "reasons": reasons or ["Sin señales estructurales destacadas"],
        "caveat": "No evalúa reputación ni maliciosidad; requiere fuentes CTI",
    }
