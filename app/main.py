import asyncio
import json
import logging
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .ai import AIResponseError, AIUnavailable, ai_status, analyze as ai_analyze
from .api_v3 import router as api_v3_router
from .analysis import score_identities
from .cache import dns_cache, http_cache
from .config import APP_MOTTO, APP_NAME, APP_TAGLINE, DATA_DIR, WEB_DIR, settings
from .correlation import correlate
from .db import db
from .engine import engine
from .evidence import (
    create_evidence,
    evidence_summary,
    export_evidence_csv,
    record_entity_finding,
    update_evidence,
    verify_evidence,
)
from .exif import analyze_image
from .geoint import collect_locations
from .metrics import configure_logging, data_dir_size, metrics, resource_snapshot
from .models import ENTITY_TYPES, detect_type
from .modules import REGISTRY
from .modules.username import PROFILE_URLS as MANUAL_PROFILE_URLS
from .reports import REPORT_TYPES, render_report
from .resilience import breakers
from .security import RateLimiter, UnsafeURLError, UploadRejected, sanitize_filename, sanitize_text, validate_upload
from .timeline import collect_timeline, timeline_csv

configure_logging()
log = logging.getLogger("osint")

SESSION_TOKEN = secrets.token_urlsafe(32)
STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
rate_limiter = RateLimiter(rate_per_minute=300, burst=120)


def _validate_ai_base_url(url: str) -> str:
    val = (url or "").strip()
    if not val:
        return ""
    if any(c.isspace() for c in val):
        raise HTTPException(400, "URL base de IA no válida")
    parsed = urlparse(val)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise HTTPException(400, "URL base de IA no válida: solo se permiten esquemas http o https")
    return val


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await engine.start()
    yield
    await engine.stop()


app = FastAPI(title=f"{APP_NAME} — {APP_TAGLINE}", version=__version__, lifespan=lifespan)
app.include_router(api_v3_router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"], www_redirect=False)


class CaseIn(BaseModel):
    name: str = ""
    notes: str | None = None
    layout: dict | None = None


class EntityIn(BaseModel):
    value: str
    type: str | None = None
    parent: str | None = None
    rel: str | None = None
    attrs: dict | None = None


class EdgeIn(BaseModel):
    src: str
    dst: str
    label: str = "relacionado"


class IdsIn(BaseModel):
    ids: list[str]


class VerdictIn(BaseModel):
    verdict: str | None = None


class ManualCheckIn(BaseModel):
    site: str
    exists: bool


class _Collector:
    """Recoge los eventos de un cálculo síncrono para devolverlos en la respuesta HTTP."""

    def __init__(self, case_id: int):
        self.case_id = case_id
        self.entities: dict[str, dict] = {}

    def emit(self, ev: dict) -> None:
        if ev.get("type") == "entity" and ev.get("entity"):
            self.entities[ev["entity"]["id"]] = ev["entity"]


class ScanIn(BaseModel):
    entity_id: str
    modules: list[str] | None = None
    depth: int = 0


class DetectIn(BaseModel):
    value: str


class AnalyzeIn(BaseModel):
    ai: bool = False


class EvidenceIn(BaseModel):
    source: str = Field(min_length=1, max_length=200)
    method: str = Field(default="manual", max_length=100)
    content: Any
    entity_id: str | None = Field(default=None, max_length=4096)
    url: str | None = Field(default=None, max_length=2048)
    published_at: float | None = None
    collected_at: float | None = None
    transforms: list[str] | None = None
    verification: str = "unverified"
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    notes: str = Field(default="", max_length=10000)


class EvidenceMetaIn(BaseModel):
    verification: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    notes: str | None = Field(default=None, max_length=10000)


class AIAnalyzeIn(BaseModel):
    agent: str = Field(default="director", max_length=40)
    question: str = Field(default="", max_length=2000)


class BackupIn(BaseModel):
    name: str = ""


def _case(case_id: int) -> dict:
    c = db.get_case(case_id)
    if not c:
        raise HTTPException(404, "Caso no encontrado")
    return c


@app.get("/api/meta")
def meta():
    return {
        "entity_types": ENTITY_TYPES,
        "modules": [
            {**m.meta(), "ready": all(settings.key(k) for k in m.keys)}
            for m in REGISTRY.values()
        ] + [
            {"name": "photo_match", "title": "Comparación de fotos de perfil", "description": "", "inputs": [],
             "keys": [], "optional_keys": [], "sources": [], "ready": True},
            {"name": "ai_verify", "title": "Verificación con IA", "description": "", "inputs": [],
             "keys": [], "optional_keys": [], "sources": [], "ready": True},
        ],
        "ai_ready": bool(settings.get("ai_base_url") and settings.get("ai_model")),
        "platform": {
            "name": f"{APP_NAME} — {APP_TAGLINE}",
            "motto": APP_MOTTO,
            "schema": db.schema_version(),
        },
    }


@app.get("/api/health")
def health():
    resources = resource_snapshot()
    return {
        "status": "ok",
        "version": __version__,
        "schema": db.schema_version(),
        "fts": db.fts_available,
        "engines": {
            "database": "ok",
            "http": "ok" if engine.http is not None else "starting",
            "ai": "configured" if ai_status()["configured"] else "optional",
        },
        "resources": resources,
        "tables": db.table_counts(),
        "uptime_s": metrics.snapshot()["uptime_s"],
    }


@app.get("/api/system/metrics")
def system_metrics():
    return {
        "metrics": metrics.snapshot(),
        "resources": resource_snapshot(),
        "data_dir_bytes": data_dir_size(),
        "cache": {"http": http_cache.stats(), "dns": dns_cache.stats()},
        "circuit_breakers": breakers.snapshot(),
        "tables": db.table_counts(),
        "schema": db.schema_version(),
    }


@app.get("/api/adapters")
def adapters():
    latest = db.latest_module_runs()
    items = []
    for module in REGISTRY.values():
        meta = module.meta()
        breaker = breakers.get(f"module:{module.name}")
        last = latest.get(module.name) or {}
        required_ok = (not module.keys) or all(settings.key(k) for k in module.keys)
        state = "degraded" if breaker.state.value == "open" else ("configured" if module.keys and required_ok else "ready")
        meta.update({
            "ready": required_ok,
            "state": state,
            "breaker": breaker.snapshot(),
            "last_run": last or None,
        })
        items.append(meta)
    categories = {}
    for item in items:
        categories[item["category"]] = categories.get(item["category"], 0) + 1
    return {
        "adapters": sorted(items, key=lambda x: (x["category"], x["name"])),
        "categories": categories,
        "total": len(items),
        "policy": "Las fuentes opcionales sin clave se omiten; el fallo de una fuente no detiene la investigación.",
    }


@app.get("/api/ai/status")
def ai_status_endpoint():
    return ai_status()


@app.post("/api/detect")
def detect(body: DetectIn):
    return {"type": detect_type(body.value)}


@app.get("/api/settings")
def get_settings():
    return settings.public()


@app.put("/api/settings")
def put_settings(body: dict):
    changes = dict(body)
    if "ai_base_url" in changes:
        if not isinstance(changes["ai_base_url"], str):
            raise HTTPException(400, "URL base de IA no válida")
        changes["ai_base_url"] = _validate_ai_base_url(changes["ai_base_url"])
    settings.update(changes)
    return settings.public()


@app.get("/api/cases")
def list_cases():
    return db.list_cases()


@app.post("/api/cases")
def create_case(body: CaseIn):
    return db.create_case(body.name)


@app.get("/api/cases/{case_id}")
def get_case(case_id: int):
    return {"case": _case(case_id), **db.graph(case_id)}


@app.get("/api/cases/{case_id}/dashboard")
def case_dashboard(case_id: int):
    case = _case(case_id)
    counts = db.case_counts(case_id)
    evidence = evidence_summary(case_id)
    run_stats = db.run_stats(case_id)
    recent_runs = db.recent_runs(case_id, 12)
    modules = db.module_stats(case_id)
    jobs = db.list_jobs(case_id, 10)
    graph = db.graph(case_id)
    roots = [e for e in graph["entities"] if e.get("root")]
    accounts = [e for e in graph["entities"] if e["type"] == "account"]
    confirmed = [a for a in accounts if (a.get("attrs") or {}).get("_verdict") == "confirmada"]
    sources_ok = sum(1 for m in modules if m["status"] in ("ok", "empty"))
    sources_error = sum(1 for m in modules if m["status"] == "error")
    activity = [
        {
            "kind": "run", "at": run.get("finished") or run.get("started"),
            "title": f"{run.get('module')} · {run.get('status')}",
            "detail": run.get("message") or "", "entity_id": run.get("entity_id"),
        }
        for run in recent_runs
    ]
    for item in evidence.get("recent", []):
        activity.append({
            "kind": "evidence", "at": item.get("collected_at"),
            "title": f"Evidencia · {item.get('source')}", "detail": item.get("method") or "",
            "entity_id": item.get("entity_id"),
        })
    activity.sort(key=lambda x: x.get("at") or 0, reverse=True)
    return {
        "case": case,
        "counts": counts,
        "evidence": evidence,
        "runs": run_stats,
        "jobs": jobs,
        "modules": modules,
        "roots": [{"id": r["id"], "type": r["type"], "label": r.get("label"), "value": r["value"]} for r in roots[:10]],
        "identity": {
            "accounts": len(accounts),
            "confirmed": len(confirmed),
            "high_confidence": sum(1 for a in accounts if ((a.get("attrs") or {}).get("Confianza") or 0) >= 70),
        },
        "sources": {
            "ok": sources_ok,
            "errors": sources_error,
            "circuit_open": sum(1 for b in breakers.snapshot() if b["state"] == "open"),
        },
        "activity": activity[:15],
        "health": {
            "schema": db.schema_version(),
            "fts": db.fts_available,
            "ai": ai_status()["configured"],
            "resources": resource_snapshot(),
        },
    }


@app.get("/api/cases/{case_id}/jobs")
def case_jobs(case_id: int, limit: int = Query(default=50, ge=1, le=200)):
    _case(case_id)
    return {"jobs": db.list_jobs(case_id, limit)}


@app.get("/api/cases/{case_id}/intelligence")
async def case_intelligence(case_id: int):
    _case(case_id)
    return await asyncio.to_thread(correlate, case_id)


@app.get("/api/cases/{case_id}/geoint")
def case_geoint(case_id: int):
    _case(case_id)
    return collect_locations(case_id)


@app.get("/api/cases/{case_id}/geoint/export")
def case_geoint_export(case_id: int):
    case = _case(case_id)
    payload = json.dumps(collect_locations(case_id), ensure_ascii=False)
    name = sanitize_filename(case["name"], "caso")
    return Response(
        payload, media_type="application/geo+json",
        headers={"Content-Disposition": f'attachment; filename="geoint_{name}.geojson"'},
    )


@app.get("/api/cases/{case_id}/timeline")
def case_timeline(case_id: int):
    _case(case_id)
    return collect_timeline(case_id)


@app.get("/api/cases/{case_id}/timeline/export")
def case_timeline_export(case_id: int, format: str = Query(default="csv", pattern="^(csv|json)$")):
    case = _case(case_id)
    name = sanitize_filename(case["name"], "caso")
    if format == "json":
        payload = json.dumps(collect_timeline(case_id), ensure_ascii=False, indent=2)
        media = "application/json"
        filename = f"timeline_{name}.json"
    else:
        payload = timeline_csv(case_id)
        media = "text/csv; charset=utf-8"
        filename = f"timeline_{name}.csv"
    return Response(payload, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@app.patch("/api/cases/{case_id}")
def update_case(case_id: int, body: CaseIn):
    _case(case_id)
    return db.update_case(case_id, name=body.name or None, notes=body.notes, layout=body.layout)


@app.delete("/api/cases/{case_id}")
def delete_case(case_id: int):
    db.delete_case(case_id)
    return {"ok": True}


@app.post("/api/cases/{case_id}/entities")
def add_entity(case_id: int, body: EntityIn):
    _case(case_id)
    value = body.value.strip()
    if not value:
        raise HTTPException(400, "Valor vacío")
    etype = body.type or detect_type(value)
    if etype not in ENTITY_TYPES:
        raise HTTPException(400, "Tipo desconocido")
    parent = db.get_entity(case_id, body.parent) if body.parent else None
    ent, created = db.upsert_entity(case_id, etype, value, body.attrs or {}, root=not parent)
    if created:
        record_entity_finding(case_id, ent, "manual", "Entrada manual del analista", confidence=0.7)
    if parent:
        db.add_edge(case_id, parent["id"], ent["id"], body.rel or "relacionado", "manual")
    db.touch(case_id)
    return ent


@app.post("/api/cases/{case_id}/entities/delete")
def delete_entities(case_id: int, body: IdsIn):
    _case(case_id)
    n = db.delete_entities(case_id, body.ids[:20000])
    db.touch(case_id)
    return {"deleted": n}


@app.post("/api/cases/{case_id}/edges")
def add_manual_edge(case_id: int, body: EdgeIn):
    _case(case_id)
    label = " ".join(body.label.split())[:60] or "relacionado"
    if body.src == body.dst or not db.get_entity(case_id, body.src) or not db.get_entity(case_id, body.dst):
        raise HTTPException(400, "Entidades no válidas")
    db.add_edge(case_id, body.src, body.dst, label, "manual")
    db.touch(case_id)
    return {"src": body.src, "dst": body.dst, "label": label, "source": "manual"}


@app.post("/api/cases/{case_id}/edges/delete")
def delete_manual_edge(case_id: int, body: EdgeIn):
    _case(case_id)
    return {"ok": db.delete_edge(case_id, body.src, body.dst, body.label)}


@app.put("/api/cases/{case_id}/verdict/{eid:path}")
def set_verdict(case_id: int, eid: str, body: VerdictIn):
    _case(case_id)
    if body.verdict not in (None, "confirmada", "descartada"):
        raise HTTPException(400, "Veredicto no válido")
    ent = db.update_attrs(case_id, eid, {"_verdict": body.verdict}, replace=True)
    if not ent:
        raise HTTPException(404, "Entidad no encontrada")
    job = _Collector(case_id)
    score_identities(job)
    job.entities.setdefault(ent["id"], db.get_entity(case_id, ent["id"]))
    db.touch(case_id)
    return {"entities": list(job.entities.values())}


@app.post("/api/cases/{case_id}/manual-check/{eid:path}")
def manual_check(case_id: int, eid: str, body: ManualCheckIn):
    """Resultado de un sitio bloqueado que el usuario comprobó en su navegador."""
    _case(case_id)
    ent = db.get_entity(case_id, eid)
    if not ent or ent["type"] != "username":
        raise HTTPException(404, "Entidad no encontrada")
    a = ent["attrs"]
    if body.site == "*":
        out = db.update_attrs(case_id, eid, {"_bloq_sitios": {}, "_bloq_perfiles": []}, replace=True)
        return {"entities": [out], "edge": None}
    sites = dict(a.get("_bloq_sitios") or {})
    url = sites.pop(body.site, None)
    platforms = [p for p in a.get("_bloq_perfiles") or [] if p != body.site]
    if url is None and body.site in (a.get("_bloq_perfiles") or []):
        url = MANUAL_PROFILE_URLS.get(body.site, "").format(ent["value"]) or None
    out = [db.update_attrs(case_id, eid, {"_bloq_sitios": sites, "_bloq_perfiles": platforms}, replace=True)]
    edge = None
    if body.exists and url:
        acc, _ = db.upsert_entity(case_id, "account", url, {
            "Plataforma": body.site, "Usuario": ent["value"], "Verificación": "Comprobado a mano en el navegador",
            "_links": [["Abrir perfil", url]], "_fuentes": ["Comprobación manual"]}, pivot=False)
        db.add_edge(case_id, eid, acc["id"], "cuenta", "manual")
        edge = {"src": eid, "dst": acc["id"], "label": "cuenta", "source": "manual"}
        out.append(acc)
    db.touch(case_id)
    return {"entities": out, "edge": edge}


@app.delete("/api/cases/{case_id}/entities/{eid:path}")
def delete_entity(case_id: int, eid: str):
    db.delete_entity(case_id, eid)
    return {"ok": True}


@app.post("/api/cases/{case_id}/scan")
async def scan(case_id: int, body: ScanIn):
    _case(case_id)
    if not db.get_entity(case_id, body.entity_id):
        raise HTTPException(404, "Entidad no encontrada")
    job = engine.start_scan(case_id, body.entity_id, body.modules, body.depth)
    return {"job_id": job.id}


@app.post("/api/cases/{case_id}/read-accounts")
async def read_accounts(case_id: int):
    _case(case_id)
    return {"job_id": engine.start_batch(case_id, "account_page").id}


@app.post("/api/cases/{case_id}/analyze")
async def analyze(case_id: int, body: AnalyzeIn):
    _case(case_id)
    job = engine.start_analysis(case_id, body.ai)
    return {"job_id": job.id}


@app.get("/api/cases/{case_id}/evidence")
def list_evidence(
    case_id: int,
    q: str | None = Query(default=None, max_length=200),
    verification: str | None = Query(default=None, max_length=30),
    entity_id: str | None = Query(default=None, max_length=4096),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    _case(case_id)
    return {
        "evidence": db.list_evidence(case_id, q=q, verification=verification, entity_id=entity_id, limit=limit, offset=offset),
        "stats": db.evidence_stats(case_id),
        "fts": db.fts_available,
        "chain_of_custody": "append-only · SHA-256 · original preservado",
    }


@app.post("/api/cases/{case_id}/evidence", status_code=201)
def add_evidence(case_id: int, body: EvidenceIn):
    _case(case_id)
    try:
        item, created = create_evidence(
            case_id,
            source=body.source,
            method=body.method,
            content=body.content,
            entity_id=body.entity_id,
            url=body.url,
            published_at=body.published_at,
            collected_at=body.collected_at,
            transforms=body.transforms,
            verification=body.verification,
            confidence=body.confidence,
            notes=body.notes,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"evidence": item, "created": created}


@app.get("/api/evidence/{evidence_id}")
def get_evidence(evidence_id: str):
    item = db.get_evidence(evidence_id)
    if not item:
        raise HTTPException(404, "Evidencia no encontrada")
    return item


@app.patch("/api/evidence/{evidence_id}")
def patch_evidence(evidence_id: str, body: EvidenceMetaIn):
    try:
        return update_evidence(evidence_id, verification=body.verification, confidence=body.confidence, notes=body.notes)
    except ValueError as exc:
        status = 404 if "no encontrada" in str(exc).lower() else 400
        raise HTTPException(status, str(exc)) from exc


@app.post("/api/evidence/{evidence_id}/verify")
def verify_evidence_endpoint(evidence_id: str):
    try:
        return verify_evidence(evidence_id)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/cases/{case_id}/evidence/export")
def export_evidence(case_id: int):
    case = _case(case_id)
    payload = export_evidence_csv(case_id)
    name = sanitize_filename(case["name"], "caso")
    return Response(
        payload, media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="evidence_{name}.csv"'},
    )


@app.get("/api/reports/types")
def report_types():
    return {"types": [{"id": key, "title": value} for key, value in REPORT_TYPES.items()], "formats": ["json", "md", "html", "csv", "pdf"]}


@app.get("/api/cases/{case_id}/report")
def case_report(
    case_id: int,
    format: str = Query(default="html", pattern="^(json|md|html|csv|pdf)$"),
    type: str = Query(default="full", pattern="^(identity|domain|infrastructure|socmint|geoint|threat|timeline|document|executive|full)$"),
):
    _case(case_id)
    try:
        content, media_type, filename = render_report(case_id, format, type)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return Response(
        content, media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/cases/{case_id}/ai/analyze")
async def case_ai_analyze(case_id: int, body: AIAnalyzeIn):
    _case(case_id)
    if engine.http is None:
        raise HTTPException(503, "Motor HTTP no inicializado")
    try:
        return await ai_analyze(case_id, body.agent, body.question, engine.http)
    except AIUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    except AIResponseError as exc:
        raise HTTPException(502, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    record = db.get_job(job_id)
    if not record:
        raise HTTPException(404, "Trabajo no encontrado")
    record["events"] = db.get_job_events(job_id)
    record["live"] = job_id in engine.jobs and not engine.jobs[job_id].done
    return record


@app.get("/api/jobs/{job_id}/events")
async def job_events(job_id: str, after: int = Query(default=-1, ge=-1)):
    job = engine.jobs.get(job_id)
    if not job:
        record = db.get_job(job_id)
        if not record:
            raise HTTPException(404, "Trabajo no encontrado")
        events = db.get_job_events(job_id, after_seq=after)

        async def replay():
            for item in events:
                yield f"data: {json.dumps(item['payload'], ensure_ascii=False, default=str)}\n\n"
            yield f"data: {json.dumps({'type': 'stream_end', 'status': record['status']}, ensure_ascii=False)}\n\n"

        return StreamingResponse(replay(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

    async def gen():
        prior_count = max(0, job.seq - len(job.events))
        for item in db.get_job_events(job_id, after_seq=after):
            if item["seq"] <= prior_count:
                yield f"data: {json.dumps(item['payload'], ensure_ascii=False, default=str)}\n\n"
        async for ev in job.stream():
            if ev is None:
                yield ": ping\n\n"
            else:
                yield f"data: {json.dumps(ev, ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.post("/api/jobs/{job_id}/resume")
async def resume_job(job_id: str):
    try:
        job = engine.resume_job(job_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"ok": True, "job_id": job.id}


@app.post("/api/jobs/{job_id}/cancel")
async def cancel_job(job_id: str):
    job = engine.jobs.get(job_id)
    if not job:
        record = db.get_job(job_id)
        if not record:
            raise HTTPException(404, "Trabajo no encontrado")
        if record["status"] == "running":
            db.set_job_status(job_id, "interrupted", "Cancelado sin proceso activo")
        return {"ok": True, "cancelled": False, "persisted": True}
    cancelled = engine.cancel_job(job_id)
    return {"ok": True, "cancelled": cancelled}


@app.post("/api/cases/{case_id}/image")
async def upload_image(case_id: int, file: UploadFile = File(...)):
    _case(case_id)
    data = await file.read(40 * 1024 * 1024 + 1)
    try:
        validate_upload(data, file.filename or "imagen", kind="image", max_bytes=40 * 1024 * 1024)
    except UploadRejected as exc:
        raise HTTPException(413 if "grande" in str(exc) else 400, str(exc)) from exc
    try:
        info = analyze_image(data, sanitize_filename(file.filename or "imagen"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"No se pudo leer la imagen: {e}") from e
    info["_fuentes"] = ["Metadatos EXIF"]
    with db.batch():
        img, _ = db.upsert_entity(case_id, "image", info["SHA256"], info, root=True)
        h, _ = db.upsert_entity(case_id, "hash", info["SHA256"], {"_fuentes": ["Metadatos EXIF"]})
        record_entity_finding(case_id, img, "image_upload", "Archivo analizado (EXIF)", confidence=0.9)
        db.add_edge(case_id, img["id"], h["id"], "sha256", "exif")
        if "_lat" in info:
            lat, lon = info["_lat"], info["_lon"]
            loc, _ = db.upsert_entity(case_id, "location", f"{lat}, {lon}", {
                "_lat": lat, "_lon": lon, "Precisión": "GPS de la foto",
                "_links": [["Google Maps", f"https://www.google.com/maps?q={lat},{lon}"],
                           ["OpenStreetMap", f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"]],
                "_fuentes": ["Metadatos EXIF"],
            }, pivot=False)
            db.add_edge(case_id, img["id"], loc["id"], "tomada en", "exif")
        for key, rel in (("Autor", "autor"), ("Propietario cámara", "propietario"), ("Autor (Windows)", "autor")):
            if info.get(key) and len(info[key]) > 2:
                p, _ = db.upsert_entity(case_id, "person", info[key], {"_fuentes": ["Metadatos EXIF"]}, pivot=False)
                db.add_edge(case_id, img["id"], p["id"], rel, "exif")
        db.touch(case_id)
    return {"entity": img}


@app.get("/api/cases/{case_id}/export")
def export_case(case_id: int):
    case = _case(case_id)
    payload = {"exported": time.strftime("%Y-%m-%d %H:%M:%S"), "case": case, **db.graph(case_id)}
    name = "".join(ch if ch.isalnum() else "_" for ch in case["name"])[:40] or "caso"
    return Response(
        json.dumps(payload, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="osint_{name}.json"'},
    )


MAX_IMPORT_BYTES = 25 * 1024 * 1024
MAX_IMPORT_ITEMS = 50000


@app.post("/api/import")
async def import_case(file: UploadFile = File(...)):
    raw = await file.read(MAX_IMPORT_BYTES + 1)
    if len(raw) > MAX_IMPORT_BYTES:
        raise HTTPException(413, "Archivo demasiado grande (máx. 25 MB)")
    try:
        validate_upload(raw, file.filename or "caso.json", kind="any", max_bytes=MAX_IMPORT_BYTES)
    except UploadRejected as exc:
        raise HTTPException(400, str(exc)) from exc
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise HTTPException(400, "JSON no válido") from e
    if not isinstance(data, dict) or not isinstance(data.get("case"), dict):
        raise HTTPException(400, "Archivo de caso no válido")
    src_case = data["case"]
    raw_entities = data.get("entities", [])
    raw_edges = data.get("edges", [])
    if not isinstance(raw_entities, list) or not isinstance(raw_edges, list):
        raise HTTPException(400, "Formato de entidades o aristas no válido")
    if len(raw_entities) > MAX_IMPORT_ITEMS or len(raw_edges) > MAX_IMPORT_ITEMS:
        raise HTTPException(400, f"El archivo supera el máximo de {MAX_IMPORT_ITEMS} elementos")

    validated_entities: list[tuple[str, str, dict, bool, bool, str | None]] = []
    for e in raw_entities:
        if not isinstance(e, dict):
            raise HTTPException(400, "Entidad mal formada en el archivo")
        etype = e.get("type")
        val = e.get("value")
        attrs = e.get("attrs") or {}
        if not isinstance(etype, str) or etype not in ENTITY_TYPES:
            raise HTTPException(400, f"Tipo de entidad no válido: {etype}")
        if not isinstance(val, str) or not val.strip() or len(val) > 4096:
            raise HTTPException(400, "Valor de entidad vacío o demasiado largo")
        if not isinstance(attrs, dict):
            raise HTTPException(400, "Atributos de entidad no válidos")
        orig_id = e.get("id") if isinstance(e.get("id"), str) else None
        validated_entities.append((etype, val, attrs, bool(e.get("root", False)), bool(e.get("pivot", True)), orig_id))

    with db.batch():
        case_name = str(src_case.get("name") or "Importado").strip()[:120] or "Importado"
        case = db.create_case(case_name + " (importado)")
        id_map: dict[str, str] = {}
        valid_ids: set[str] = set()
        for etype, val, attrs, is_root, is_pivot, orig_id in validated_entities:
            ent, _ = db.upsert_entity(case["id"], etype, val, attrs, root=is_root, pivot=is_pivot)
            valid_ids.add(ent["id"])
            id_map[ent["id"]] = ent["id"]
            if orig_id:
                id_map[orig_id] = ent["id"]

        for ed in raw_edges:
            if not isinstance(ed, dict):
                raise HTTPException(400, "Arista mal formada en el archivo")
            raw_src = ed.get("src")
            raw_dst = ed.get("dst")
            if not isinstance(raw_src, str) or not isinstance(raw_dst, str):
                raise HTTPException(400, "Arista con identificadores no válidos")
            src = id_map.get(raw_src)
            dst = id_map.get(raw_dst)
            if not src or not dst or src not in valid_ids or dst not in valid_ids:
                raise HTTPException(400, "Arista apunta a una entidad inexistente en el caso")
            if src == dst:
                continue
            label = " ".join(str(ed.get("label") or "relacionado").split())[:60] or "relacionado"
            source = str(ed.get("source") or "import").strip()[:60] or "import"
            db.add_edge(case["id"], src, dst, label, source)

        if isinstance(src_case.get("notes"), str) and src_case["notes"]:
            db.update_case(case["id"], notes=src_case["notes"][:200000])
        if isinstance(src_case.get("layout"), dict):
            db.update_case(case["id"], layout=src_case["layout"])
    return case


@app.post("/api/system/backup")
def create_backup(body: BackupIn):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    name = sanitize_filename(body.name, "") or f"osintfsocietyhunter-{stamp}"
    if not name.endswith(".db"):
        name += ".db"
    path = DATA_DIR / "backups" / name
    result = db.backup_to(path)
    return {"ok": True, "path": result, "bytes": Path(result).stat().st_size if Path(result).exists() else 0}


@app.post("/api/system/maintenance")
def maintenance():
    db.checkpoint()
    return {"ok": True, "tables": db.table_counts()}


@app.post("/api/system/cache/clear")
def clear_cache():
    return {"ok": True, "cleared": {"http": http_cache.invalidate(), "dns": dns_cache.invalidate()}}


@app.post("/api/system/circuit-breakers/reset")
def reset_breakers(name: str | None = Query(default=None, max_length=100)):
    breakers.reset(name or None)
    return {"ok": True, "circuit_breakers": breakers.snapshot()}


@app.get("/")
def index():
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assets = ["app.js", "style.css", "i18n.js", "i18n-en.js"]
    if (WEB_DIR / "platform.js").exists():
        assets.append("platform.js")
    if (WEB_DIR / "platform.css").exists():
        assets.append("platform.css")
    for asset in assets:
        path = WEB_DIR / asset
        if path.exists():
            version = int(path.stat().st_mtime)
            html = html.replace(f'"{asset}"', f'"{asset}?v={version}"')
    meta_tag = f'  <meta name="osint-token" content="{SESSION_TOKEN}">\n</head>'
    html = html.replace("</head>", meta_tag, 1)
    resp = Response(html, media_type="text/html", headers={"Cache-Control": "no-cache"})
    resp.set_cookie("osint_token", SESSION_TOKEN, samesite="strict", httponly=False, path="/")
    return resp


@app.exception_handler(UnsafeURLError)
async def unsafe_url_handler(request: Request, exc: UnsafeURLError):
    return JSONResponse(
        {"detail": str(exc), "request_id": getattr(request.state, "request_id", "")},
        status_code=400,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "")
    log.exception("Unhandled error [%s] %s %s", request_id, request.method, request.url.path)
    return JSONResponse(
        {"detail": "Error interno controlado", "request_id": request_id},
        status_code=500,
        headers={"X-Request-ID": request_id},
    )


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
    request.state.request_id = request_id
    client = request.client.host if request.client else "local"

    if request.url.path.startswith("/api/") and request.method in STATE_CHANGING_METHODS:
        if not rate_limiter.allow(client):
            return JSONResponse(
                {"detail": "Demasiadas peticiones. Inténtalo de nuevo en unos segundos.", "request_id": request_id},
                status_code=429,
                headers={"Retry-After": str(rate_limiter.retry_after()), "X-Request-ID": request_id},
            )
        token = request.headers.get("x-osint-token") or ""
        if not token or not secrets.compare_digest(token, SESSION_TOKEN):
            return JSONResponse(
                {"detail": "Token de sesión no válido o ausente", "request_id": request_id},
                status_code=403, headers={"X-Request-ID": request_id},
            )

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=(), payment=()"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob: https:; font-src 'self' data:; connect-src 'self'; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    )
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    elif not request.url.path.startswith(("/api/", "/vendor/")):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


app.mount("/", StaticFiles(directory=WEB_DIR), name="web")
