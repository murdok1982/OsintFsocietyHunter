"""API 3.0 — motores avanzados bajo `/api/v3`.

Los endpoints existentes permanecen intactos. Este router añade contratos
estrictos, validación Pydantic y errores controlados sin stack traces.
"""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from . import (
    agents,
    cti,
    custody,
    doc_guard,
    entity_resolution,
    evaluation,
    geoint3,
    graph_intel,
    infra_intel,
    privacy,
    rag,
    reasoning,
    reporting3,
    source_registry,
    temporal_intel,
)
from .db import db
from .security import UploadRejected, sanitize_text

router = APIRouter(prefix="/api/v3")


def _case(case_id: int) -> dict:
    case = db.get_case(case_id)
    if not case:
        raise HTTPException(404, "Caso no encontrado")
    return case


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, KeyError):
        return HTTPException(404, str(exc).strip("'"))
    if isinstance(exc, UploadRejected):
        return HTTPException(400, str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(400, str(exc))
    return HTTPException(500, "Error interno controlado")


class ReliabilityIn(BaseModel):
    source: str = Field(min_length=1, max_length=120)
    independence: float | None = Field(default=None, ge=0, le=1)
    freshness: float | None = Field(default=None, ge=0, le=1)
    coverage: float | None = Field(default=None, ge=0, le=1)
    bias: float | None = Field(default=None, ge=0, le=1,
                               description="1 = sin sesgo conocido; 0 = sesgo extremo")
    reproducibility: float | None = Field(default=None, ge=0, le=1)
    availability: float | None = Field(default=None, ge=0, le=1)
    sample_size: int = Field(default=0, ge=0, le=1_000_000)
    rationale: str = Field(default="", max_length=4000)
    usage_terms: str = Field(default="", max_length=1000)
    case_id: int | None = None


class ReviewIn(BaseModel):
    status: str = Field(pattern="^(candidate|needs_review|confirmed|rejected)$")
    reviewer: str = Field(default="local-analyst", max_length=120)
    notes: str = Field(default="", max_length=2000)


class TemporalIn(BaseModel):
    src: str = Field(min_length=1, max_length=4096)
    dst: str = Field(min_length=1, max_length=4096)
    rel: str = Field(default="relacionado", max_length=120)
    valid_from: float | None = None
    valid_until: float | None = None
    event_time: float | None = None
    published_at: float | None = None
    observed_at: float | None = None
    first_seen: float | None = None
    last_seen: float | None = None
    confidence: float = Field(default=0.5, ge=0, le=1)
    evidence_ids: list[str] = Field(default_factory=list, max_length=200)
    status: str = Field(default="observed",
                        pattern="^(observed|inferred|hypothesis|verified|expired|disputed)$")
    notes: str = Field(default="", max_length=2000)


class PathIn(BaseModel):
    src: str = Field(min_length=1, max_length=4096)
    dst: str = Field(min_length=1, max_length=4096)
    max_depth: int = Field(default=8, ge=1, le=30)


class IndicatorIn(BaseModel):
    value: str = Field(min_length=1, max_length=2048)
    kind: str | None = Field(default=None, max_length=40)
    tlp: str = Field(default="AMBER", max_length=20)
    confidence: float = Field(default=0.5, ge=0, le=1)
    valid_until: float | None = None
    sources: list[str] = Field(default_factory=list, max_length=50)
    labels: list[str] = Field(default_factory=list, max_length=50)
    meta: dict = Field(default_factory=dict)


class StixIn(BaseModel):
    bundle: dict


class AnnotationIn(BaseModel):
    author: str = Field(default="local-analyst", max_length=120)
    note: str = Field(min_length=1, max_length=10000)


class HypothesisReviewIn(BaseModel):
    status: str = Field(pattern="^(hypothesis|supported|verified|refuted)$")
    reviewer: str = Field(default="local-analyst", max_length=120)
    note: str = Field(default="", max_length=1000)


class AgentRunIn(BaseModel):
    question: str = Field(default="", max_length=2000)


class RagQuery(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=8, ge=1, le=50)


class PrivacyIn(BaseModel):
    purpose: str = Field(default="", max_length=2000)
    legal_basis: str = Field(default="", max_length=1000)
    scope: str = Field(default="", max_length=2000)
    justification: str = Field(default="", max_length=4000)
    data_categories: list[str] = Field(default_factory=list, max_length=50)
    sensitivity: str = Field(default="standard", pattern="^(standard|elevated|sensitive|restricted)$")
    retention_days: int = Field(default=365, ge=1, le=3650)
    restrictions: list[str] = Field(default_factory=list, max_length=50)
    review_status: str = Field(default="pending", pattern="^(pending|approved|rejected|needs_changes)$")


class MinimizeIn(BaseModel):
    redact: bool = True
    pseudonymize: bool = False


class DeleteIn(BaseModel):
    confirm: str = Field(min_length=1, max_length=200)


class InfraIn(BaseModel):
    target: str = Field(min_length=1, max_length=253)
    allow_network: bool = False


class CompareGeoIn(BaseModel):
    a: str = Field(min_length=1, max_length=4096)
    b: str = Field(min_length=1, max_length=4096)


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": "3.0.0",
        "schema_version": db.schema_version(),
        "engines": 18,
        "signing": custody.signing_status()["algorithm"],
        "fts": db.fts_available,
    }


@router.get("/sources")
def sources() -> dict:
    return source_registry.catalog_summary()


@router.post("/sources/reliability")
def evaluate_source(body: ReliabilityIn) -> dict:
    try:
        result = source_registry.save_reliability(
            body.source,
            {
                "independence": body.independence,
                "freshness": body.freshness,
                "coverage": body.coverage,
                "bias": body.bias,
                "reproducibility": body.reproducibility,
                "availability": body.availability,
            },
            sample_size=body.sample_size,
            rationale=body.rationale,
            usage_terms=body.usage_terms,
        )
        source_registry.log_source_evaluation(body.source, body.case_id, "local-analyst", result)
        return result
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/sources/{source}/reliability")
def source_reliability(source: str) -> dict:
    return source_registry.reliability(source)


@router.get("/cases/{case_id}/coverage")
def coverage(case_id: int) -> dict:
    _case(case_id)
    return source_registry.coverage_report(case_id, [a["id"] for a in source_registry.catalog()])


@router.get("/cases/{case_id}/entity-candidates")
def candidates(case_id: int, status: str | None = Query(default=None, max_length=40),
               limit: int = Query(default=100, ge=1, le=500)) -> dict:
    _case(case_id)
    privacy.log_case_access(case_id, "local-analyst", "entity_candidates.read")
    return {"case_id": case_id, "candidates": entity_resolution.list_candidates(case_id, status, limit),
            "stats": entity_resolution.stats(case_id)}


@router.post("/cases/{case_id}/entity-candidates/generate")
def generate_candidates(case_id: int, min_score: float = Query(default=0.55, ge=0, le=1)) -> dict:
    _case(case_id)
    try:
        items = entity_resolution.generate_candidates(case_id, min_score=min_score)
        return {"case_id": case_id, "generated": len(items), "candidates": items[:100]}
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/entity-candidates/{candidate_id}/review")
def review_candidate(case_id: int, candidate_id: str, body: ReviewIn) -> dict:
    _case(case_id)
    try:
        return entity_resolution.review_candidate(case_id, candidate_id, body.status,
                                                  reviewer=body.reviewer, notes=body.notes)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/temporal")
def temporal(case_id: int, active_at: float | None = None,
             limit: int = Query(default=200, ge=1, le=1000)) -> dict:
    _case(case_id)
    return {"case_id": case_id, "relations": temporal_intel.list_relations(case_id, active_at=active_at, limit=limit),
            "contradictions": temporal_intel.contradictions(case_id)}


@router.post("/cases/{case_id}/temporal/relations")
def add_temporal(case_id: int, body: TemporalIn) -> dict:
    _case(case_id)
    try:
        return temporal_intel.add_relation(case_id, **body.model_dump())
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/temporal/snapshots")
def snapshot(case_id: int) -> dict:
    _case(case_id)
    try:
        return temporal_intel.capture_snapshot(case_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/temporal/snapshots")
def snapshots(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "snapshots": temporal_intel.snapshots(case_id)}


@router.get("/cases/{case_id}/temporal/diff")
def snapshot_diff(case_id: int, older: str = Query(min_length=1, max_length=100),
                  newer: str = Query(min_length=1, max_length=100)) -> dict:
    _case(case_id)
    try:
        return temporal_intel.diff_snapshots(case_id, older, newer)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/temporal/replay")
def replay(case_id: int, at: float = Query(gt=0), include_estimated: bool = False) -> dict:
    _case(case_id)
    return temporal_intel.replay(case_id, at, include_estimated=include_estimated)


@router.get("/cases/{case_id}/graph")
def graph(case_id: int) -> dict:
    _case(case_id)
    try:
        return graph_intel.analyze(case_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/graph/path")
def graph_path(case_id: int, body: PathIn) -> dict:
    _case(case_id)
    try:
        return graph_intel.shortest_path(case_id, body.src, body.dst, max_depth=body.max_depth)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/graph/shared-infrastructure")
def shared_infra(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "items": graph_intel.shared_infrastructure(case_id)}


@router.get("/cases/{case_id}/graph/temporal")
def temporal_graph(case_id: int, at: float | None = None) -> dict:
    _case(case_id)
    return graph_intel.temporal_graph(case_id, at=at)


@router.get("/cases/{case_id}/geoint")
def geoint(case_id: int, max_precision: str = Query(default="city", max_length=20),
           pseudonymize: bool = False) -> dict:
    _case(case_id)
    try:
        return geoint3.export(case_id, max_precision=max_precision, pseudonymize=pseudonymize)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/geoint/compare")
def geoint_compare(case_id: int, body: CompareGeoIn) -> dict:
    _case(case_id)
    try:
        return geoint3.compare_locations(case_id, body.a, body.b)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/geoint/layers")
def geoint_layers(case_id: int) -> dict:
    _case(case_id)
    return geoint3.location_layers(case_id)


@router.get("/cases/{case_id}/geoint/sensitive")
def geoint_sensitive(case_id: int) -> dict:
    _case(case_id)
    return geoint3.sensitive_summary(case_id)


@router.get("/cases/{case_id}/cti")
def cti_list(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "indicators": cti.list_indicators(case_id), "summary": cti.summary(case_id)}


@router.post("/cases/{case_id}/cti/indicators")
def cti_add(case_id: int, body: IndicatorIn) -> dict:
    _case(case_id)
    try:
        return cti.upsert_indicator(case_id, body.value, kind=body.kind, tlp=body.tlp,
                                    confidence=body.confidence, valid_until=body.valid_until,
                                    sources=body.sources, labels=body.labels, meta=body.meta)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/cti/stix")
def cti_stix(case_id: int) -> dict:
    _case(case_id)
    return cti.to_stix(case_id)


@router.post("/cases/{case_id}/cti/stix/import")
def cti_stix_import(case_id: int, body: StixIn) -> dict:
    _case(case_id)
    try:
        return cti.from_stix(body.bundle, case_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/cti/misp")
def cti_misp(case_id: int) -> dict:
    _case(case_id)
    return cti.misp_payload(case_id)


@router.get("/cases/{case_id}/documents")
def documents(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "documents": doc_guard.list_documents(case_id),
            "duplicates": doc_guard.duplicate_documents(case_id)}


@router.post("/cases/{case_id}/documents")
async def upload_document(case_id: int, file: UploadFile = File(...),
                          allow_ocr: bool = False) -> dict:
    _case(case_id)
    data = await file.read(40 * 1024 * 1024 + 1)
    if len(data) > 40 * 1024 * 1024:
        raise HTTPException(413, "Documento demasiado grande")
    result = doc_guard.inspect_bytes(data, file.filename or "documento", allow_ocr=allow_ocr)
    if result.get("status") != "ok":
        raise HTTPException(400, result.get("error", "Documento rechazado"))
    stored = doc_guard.store_document(case_id, result)
    return {"status": "ok", "document": stored}


@router.get("/cases/{case_id}/evidence/{evidence_id}/annotations")
def annotations(case_id: int, evidence_id: str) -> dict:
    _case(case_id)
    item = db.get_evidence(evidence_id)
    if not item or item["case_id"] != case_id:
        raise HTTPException(404, "Evidencia no encontrada")
    custody.log_access(evidence_id, actor="local-analyst", action="annotations.read")
    return {"evidence_id": evidence_id, "annotations": custody.list_annotations(evidence_id)}


@router.post("/cases/{case_id}/evidence/{evidence_id}/annotations")
def add_annotation(case_id: int, evidence_id: str, body: AnnotationIn) -> dict:
    _case(case_id)
    item = db.get_evidence(evidence_id)
    if not item or item["case_id"] != case_id:
        raise HTTPException(404, "Evidencia no encontrada")
    try:
        return custody.annotate(evidence_id, author=body.author, note=body.note)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/custody/checkpoints")
def checkpoints(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "checkpoints": custody.list_checkpoints(case_id),
            "chain": custody.verify_chain(case_id), "signing": custody.signing_status()}


@router.post("/cases/{case_id}/custody/checkpoints")
def create_checkpoint(case_id: int) -> dict:
    _case(case_id)
    try:
        return custody.create_checkpoint(case_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/custody/verify")
def verify_custody(case_id: int, checkpoint_id: str | None = None) -> dict:
    _case(case_id)
    try:
        return custody.verify_checkpoint(case_id, checkpoint_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/custody/package")
def custody_package(case_id: int) -> dict:
    _case(case_id)
    try:
        return custody.export_package(case_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/custody/access")
def custody_access(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "access": custody.access_log(case_id)}


@router.get("/cases/{case_id}/hypotheses")
def hypotheses(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "hypotheses": reasoning.list_hypotheses(case_id),
            "next_steps": reasoning.next_steps(case_id)}


@router.post("/cases/{case_id}/hypotheses/generate")
def generate_hypotheses(case_id: int) -> dict:
    _case(case_id)
    try:
        return reasoning.generate_hypotheses(case_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/hypotheses/{hypothesis_id}/review")
def review_hypothesis(case_id: int, hypothesis_id: str, body: HypothesisReviewIn) -> dict:
    _case(case_id)
    try:
        return reasoning.review_hypothesis(case_id, hypothesis_id, body.status,
                                           reviewer=body.reviewer, note=body.note)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/agents")
def agent_list() -> dict:
    return {"agents": agents.list_agents(), "count": len(agents.list_agents())}


@router.post("/cases/{case_id}/agents/{agent_id}/run")
async def agent_run(case_id: int, agent_id: str, body: AgentRunIn) -> dict:
    _case(case_id)
    from .engine import engine

    try:
        return await agents.run(case_id, agent_id, body.question, http=engine.http)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/agents/runs")
def agent_runs(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "runs": agents.runs(case_id)}


@router.get("/cases/{case_id}/agents/runs/{run_id}")
def agent_run_detail(case_id: int, run_id: str) -> dict:
    _case(case_id)
    item = agents.run_record(run_id)
    if not item or item["case_id"] != case_id:
        raise HTTPException(404, "Ejecución no encontrada")
    return item


@router.get("/cases/{case_id}/rag/stats")
def rag_stats(case_id: int) -> dict:
    _case(case_id)
    return rag.stats(case_id)


@router.post("/cases/{case_id}/rag/index")
def rag_index(case_id: int, rebuild: bool = False) -> dict:
    _case(case_id)
    return rag.index_case(case_id, rebuild=rebuild)


@router.post("/cases/{case_id}/rag/search")
def rag_search(case_id: int, body: RagQuery) -> dict:
    _case(case_id)
    return rag.search(case_id, body.query, limit=body.limit)


@router.get("/cases/{case_id}/privacy")
def get_privacy(case_id: int) -> dict:
    _case(case_id)
    return {"policy": privacy.get_policy(case_id), "retention": privacy.retention_status(case_id)}


@router.put("/cases/{case_id}/privacy")
def set_privacy(case_id: int, body: PrivacyIn) -> dict:
    _case(case_id)
    try:
        return privacy.set_policy(case_id, body.model_dump())
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/privacy/pii")
def pii(case_id: int) -> dict:
    _case(case_id)
    return privacy.scan_pii(case_id)


@router.post("/cases/{case_id}/privacy/minimize")
def minimize(case_id: int, body: MinimizeIn) -> dict:
    _case(case_id)
    try:
        return privacy.minimize_export(case_id, redact=body.redact, pseudonymize=body.pseudonymize)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/privacy/access")
def access_history(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "access": privacy.access_history(case_id)}


@router.post("/cases/{case_id}/privacy/delete")
def delete_case_data(case_id: int, body: DeleteIn) -> dict:
    _case(case_id)
    try:
        return privacy.delete_case_data(case_id, confirm=body.confirm)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/infra/dns")
async def infra_dns(case_id: int, body: InfraIn) -> dict:
    _case(case_id)
    if not body.allow_network:
        raise HTTPException(400, "La consulta de red requiere allow_network=true explícito")
    try:
        result = await infra_intel.dns_records(body.target)
        infra_intel.save_snapshot(case_id, body.target, "dns", result)
        privacy.log_case_access(case_id, "local-analyst", "infra.dns")
        return result
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/infra/rdap")
async def infra_rdap(case_id: int, body: InfraIn) -> dict:
    _case(case_id)
    if not body.allow_network:
        raise HTTPException(400, "La consulta de red requiere allow_network=true explícito")
    result = await infra_intel.rdap(body.target)
    if result.get("status") == "ok":
        infra_intel.save_snapshot(case_id, body.target, "rdap", result)
    return result


@router.post("/cases/{case_id}/infra/certificates")
async def infra_certs(case_id: int, body: InfraIn) -> dict:
    _case(case_id)
    if not body.allow_network:
        raise HTTPException(400, "La consulta de red requiere allow_network=true explícito")
    result = await infra_intel.certificate_transparency(body.target)
    if result.get("status") == "ok":
        infra_intel.save_snapshot(case_id, body.target, "certificates", result)
    return result


@router.get("/cases/{case_id}/infra/snapshots")
def infra_snapshots(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "snapshots": infra_intel.snapshot_history(case_id)}


@router.get("/cases/{case_id}/infra/compare")
def infra_compare(case_id: int, older: str = Query(min_length=1), newer: str = Query(min_length=1)) -> dict:
    _case(case_id)
    try:
        return infra_intel.compare_snapshots(case_id, older, newer)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.post("/cases/{case_id}/evaluation/run")
def evaluation_run(case_id: int) -> dict:
    _case(case_id)
    try:
        return evaluation.run_all(case_id)
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)


@router.get("/cases/{case_id}/evaluation")
def evaluation_history(case_id: int) -> dict:
    _case(case_id)
    return {"case_id": case_id, "runs": evaluation.history()}


@router.get("/cases/{case_id}/report3")
def report3(case_id: int, format: str = Query(default="html", pattern="^(html|md|json|csv|pdf)$")) -> Response:
    _case(case_id)
    try:
        payload, media, filename = reporting3.render(case_id, format)
        return Response(content=payload, media_type=media,
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    except Exception as exc:  # noqa: BLE001
        raise _error(exc)
