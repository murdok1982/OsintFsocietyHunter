"""Inteligencia temporal: eventos con procedencia y separación de tipos de fecha."""

from __future__ import annotations

import csv
import io
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from .db import db

# clave de atributo -> (tipo de fecha, categoría de evento)
DATE_FIELDS: dict[str, tuple[str, str]] = {
    "Creada": ("published_at", "account"),
    "Creado": ("published_at", "account"),
    "Fecha de creación": ("published_at", "account"),
    "Miembro desde": ("published_at", "account"),
    "Registro": ("published_at", "account_registration"),
    "Publicado": ("published_at", "publication"),
    "Publicación": ("published_at", "publication"),
    "Primera publicación": ("published_at", "publication"),
    "Válido desde": ("published_at", "certificate"),
    "Emitido": ("published_at", "certificate"),
    "Not before": ("published_at", "certificate"),
    "Válido hasta": ("event_date", "certificate_expiry"),
    "Último commit": ("event_date", "commit"),
    "Primer commit": ("event_date", "commit"),
    "Primer repositorio": ("event_date", "repository"),
    "Primera captura": ("event_date", "archive"),
    "Última captura": ("event_date", "archive"),
    "Primera vez visto": ("event_date", "first_seen"),
    "Primera mención": ("event_date", "mention"),
    "Última mención": ("event_date", "mention"),
    "Fecha": ("event_date", "event"),
    "Fecha del evento": ("event_date", "event"),
    "Brecha": ("event_date", "breach"),
    "Filtración": ("event_date", "breach"),
    "Fundación": ("event_date", "organization"),
    "Fecha de registro": ("event_date", "domain_registration"),
}

MONTHS = {
    "ene": 1, "jan": 1, "feb": 2, "mar": 3, "abr": 4, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "aug": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12, "dec": 12,
}
FORMATS = (
    "%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%Y-%m", "%Y",
)


def parse_date(value) -> tuple[float, str] | None:
    """Devuelve (epoch, precisión day|month|year) o None."""
    if value in (None, "", [], {}):
        return None
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 10_000_000_000:
            ts /= 1000.0
        if 315532800 <= ts <= time.time() + 5 * 31536000:  # 1980..ahora+5a
            return ts, "day"
        return None
    text = str(value).strip()
    if not text or len(text) > 64:
        return None
    if text.isdigit() and len(text) in (10, 13):
        return parse_date(int(text))
    iso = text.replace("Z", "+00:00").replace("z", "+00:00")
    try:
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        precision = "day" if len(text) >= 10 else "month" if len(text) >= 7 else "year"
        return dt.timestamp(), precision
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp(), "day"
    except (TypeError, ValueError, IndexError):
        pass
    for fmt in FORMATS:
        try:
            dt = datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
            precision = "year" if fmt == "%Y" else "month" if fmt == "%Y-%m" else "day"
            return dt.timestamp(), precision
        except ValueError:
            continue
    m = re.match(r"^(\d{1,2})[ /.-]([A-Za-zÁÉÍÓÚáéíóú]{3,9})[ /.-](\d{4})$", text)
    if m:
        month = MONTHS.get(m.group(2)[:3].lower())
        if month:
            try:
                return datetime(int(m.group(3)), month, int(m.group(1)), tzinfo=timezone.utc).timestamp(), "day"
            except ValueError:
                return None
    return None


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def collect_timeline(case_id: int) -> dict:
    graph = db.graph(case_id)
    events: list[dict] = []
    for entity in graph["entities"]:
        attrs = entity.get("attrs") or {}
        collected_at = entity.get("created") or time.time()
        for key, (date_type, kind) in DATE_FIELDS.items():
            if key not in attrs:
                continue
            raw = _first(attrs.get(key))
            parsed = parse_date(raw)
            if not parsed:
                continue
            ts, precision = parsed
            events.append({
                "id": f"{entity['id']}:{key}",
                "entity_id": entity["id"],
                "entity_type": entity["type"],
                "entity_label": entity.get("label") or entity["value"],
                "date": ts,
                "date_iso": datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d"),
                "date_type": date_type,
                "kind": kind,
                "label": f"{key}: {raw}" if not isinstance(raw, str) else f"{key}: {raw[:120]}",
                "raw_value": str(raw)[:200],
                "field": key,
                "precision": precision,
                "provenance": {
                    "field": key,
                    "source": ", ".join(attrs.get("_fuentes") or [entity["type"]]) if isinstance(attrs.get("_fuentes"), list) else entity["type"],
                    "verification": attrs.get("Verificación") or "unverified",
                },
                "published_at": ts if date_type == "published_at" else None,
                "event_date": ts if date_type == "event_date" else None,
                "collected_at": collected_at,
                "confidence": 0.6 if precision == "year" else 0.75 if precision == "month" else 0.85,
            })
        # La recopilación siempre es un evento diferenciado.
        if collected_at:
            events.append({
                "id": f"{entity['id']}:collected",
                "entity_id": entity["id"],
                "entity_type": entity["type"],
                "entity_label": entity.get("label") or entity["value"],
                "date": collected_at,
                "date_iso": datetime.fromtimestamp(collected_at, tz=timezone.utc).strftime("%Y-%m-%d"),
                "date_type": "collected_at",
                "kind": "collection",
                "label": f"Recopilado: {entity.get('label') or entity['value']}",
                "raw_value": "",
                "field": "created",
                "precision": "day",
                "provenance": {"field": "created", "source": "sistema", "verification": "verified"},
                "published_at": None,
                "event_date": None,
                "collected_at": collected_at,
                "confidence": 1.0,
            })

    events.sort(key=lambda e: (e["date"], e["id"]))
    by_year: dict[str, int] = {}
    by_kind: dict[str, int] = {}
    for event in events:
        year = event["date_iso"][:4]
        by_year[year] = by_year.get(year, 0) + 1
        by_kind[event["kind"]] = by_kind.get(event["kind"], 0) + 1
    times = [e["date"] for e in events]
    return {
        "case_id": case_id,
        "generated_at": time.time(),
        "events": events,
        "summary": {
            "total": len(events),
            "by_year": dict(sorted(by_year.items())),
            "by_kind": dict(sorted(by_kind.items(), key=lambda kv: kv[1], reverse=True)),
            "range": {
                "from": datetime.fromtimestamp(min(times), tz=timezone.utc).strftime("%Y-%m-%d") if times else None,
                "to": datetime.fromtimestamp(max(times), tz=timezone.utc).strftime("%Y-%m-%d") if times else None,
            },
        },
        "policy": "event_date, published_at y collected_at se conservan por separado; no se mezclan.",
    }


def timeline_csv(case_id: int) -> str:
    data = collect_timeline(case_id)
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(["id", "date_iso", "date_type", "kind", "entity_id", "entity_label", "field", "precision", "source", "label"])
    for event in data["events"]:
        writer.writerow([
            event["id"], event["date_iso"], event["date_type"], event["kind"], event["entity_id"],
            event["entity_label"], event["field"], event["precision"], event["provenance"].get("source", ""), event["label"],
        ])
    return buffer.getvalue()
