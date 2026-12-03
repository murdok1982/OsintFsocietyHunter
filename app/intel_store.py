"""Esquema v4 y utilidades de persistencia para los motores 3.0.

Migración estrictamente aditiva: no elimina ni reescribe tablas existentes.
"""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from typing import Any, Iterable

SCHEMA_V4 = """
CREATE TABLE IF NOT EXISTS source_runs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER,
    source TEXT NOT NULL,
    status TEXT NOT NULL,
    items INTEGER DEFAULT 0,
    error TEXT DEFAULT '',
    started REAL,
    finished REAL,
    meta TEXT DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS source_runs_source ON source_runs(source, finished);
CREATE INDEX IF NOT EXISTS source_runs_case ON source_runs(case_id, finished);

CREATE TABLE IF NOT EXISTS source_reliability(
    source TEXT PRIMARY KEY,
    score REAL DEFAULT 0.5,
    independence REAL DEFAULT 0.5,
    freshness REAL DEFAULT 0.5,
    coverage REAL DEFAULT 0.5,
    bias REAL DEFAULT 0.5,
    reproducibility REAL DEFAULT 0.5,
    sample_size INTEGER DEFAULT 0,
    rationale TEXT DEFAULT '',
    usage_terms TEXT DEFAULT '',
    updated REAL
);

CREATE TABLE IF NOT EXISTS entity_candidates(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    a TEXT NOT NULL,
    b TEXT NOT NULL,
    score REAL NOT NULL,
    method TEXT NOT NULL,
    features TEXT DEFAULT '{}',
    status TEXT DEFAULT 'candidate',
    created REAL NOT NULL,
    reviewed REAL,
    reviewer TEXT DEFAULT '',
    notes TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS entity_candidates_case ON entity_candidates(case_id, status, score);

CREATE TABLE IF NOT EXISTS temporal_relations(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    src TEXT NOT NULL,
    dst TEXT NOT NULL,
    rel TEXT NOT NULL,
    valid_from REAL,
    valid_until REAL,
    event_time REAL,
    published_at REAL,
    observed_at REAL,
    first_seen REAL,
    last_seen REAL,
    confidence REAL DEFAULT 0.5,
    evidence_ids TEXT DEFAULT '[]',
    status TEXT DEFAULT 'observed',
    notes TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS temporal_relations_case ON temporal_relations(case_id, src, dst);
CREATE INDEX IF NOT EXISTS temporal_relations_window ON temporal_relations(case_id, first_seen, last_seen);

CREATE TABLE IF NOT EXISTS graph_snapshots(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    created REAL NOT NULL,
    nodes INTEGER NOT NULL,
    edges INTEGER NOT NULL,
    payload TEXT NOT NULL,
    root_hash TEXT
);
CREATE INDEX IF NOT EXISTS graph_snapshots_case ON graph_snapshots(case_id, created);

CREATE TABLE IF NOT EXISTS cti_indicators(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    type TEXT NOT NULL,
    value TEXT NOT NULL,
    tlp TEXT DEFAULT 'AMBER',
    confidence REAL DEFAULT 0.5,
    valid_from REAL,
    valid_until REAL,
    first_seen REAL,
    last_seen REAL,
    sources TEXT DEFAULT '[]',
    labels TEXT DEFAULT '[]',
    meta TEXT DEFAULT '{}',
    created REAL NOT NULL,
    UNIQUE(case_id, type, value)
);
CREATE INDEX IF NOT EXISTS cti_indicators_case ON cti_indicators(case_id, type);
CREATE INDEX IF NOT EXISTS cti_indicators_value ON cti_indicators(value);

CREATE TABLE IF NOT EXISTS infra_snapshots(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    target TEXT NOT NULL,
    kind TEXT NOT NULL,
    payload TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS infra_snapshots_target ON infra_snapshots(case_id, target, created);

CREATE TABLE IF NOT EXISTS evidence_annotations(
    id TEXT PRIMARY KEY,
    evidence_id TEXT NOT NULL,
    case_id INTEGER NOT NULL,
    author TEXT NOT NULL,
    note TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS evidence_annotations_evidence ON evidence_annotations(evidence_id, created);

CREATE TABLE IF NOT EXISTS evidence_checkpoints(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    seq INTEGER NOT NULL,
    root_hash TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    manifest TEXT NOT NULL,
    signature TEXT DEFAULT '',
    alg TEXT DEFAULT '',
    key_id TEXT DEFAULT '',
    public_key TEXT DEFAULT '',
    created REAL NOT NULL,
    UNIQUE(case_id, seq)
);

CREATE TABLE IF NOT EXISTS evidence_signatures(
    id TEXT PRIMARY KEY,
    evidence_id TEXT NOT NULL,
    key_id TEXT NOT NULL,
    alg TEXT NOT NULL,
    signature TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS evidence_signatures_evidence ON evidence_signatures(evidence_id);

CREATE TABLE IF NOT EXISTS evidence_access_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER,
    evidence_id TEXT,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    meta TEXT DEFAULT '{}',
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS evidence_access_case ON evidence_access_log(case_id, created);

CREATE TABLE IF NOT EXISTS hypotheses(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    statement TEXT NOT NULL,
    status TEXT DEFAULT 'hypothesis',
    confidence REAL DEFAULT 0.5,
    confidence_kind TEXT DEFAULT 'heuristic',
    rationale TEXT DEFAULT '',
    support TEXT DEFAULT '[]',
    contradict TEXT DEFAULT '[]',
    missing TEXT DEFAULT '[]',
    biases TEXT DEFAULT '[]',
    created REAL NOT NULL,
    updated REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS hypotheses_case ON hypotheses(case_id, updated);

CREATE TABLE IF NOT EXISTS hypothesis_evidence(
    hypothesis_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    stance TEXT NOT NULL,
    weight REAL DEFAULT 0.5,
    note TEXT DEFAULT '',
    PRIMARY KEY(hypothesis_id, evidence_id, stance)
);

CREATE TABLE IF NOT EXISTS ai_runs(
    id TEXT PRIMARY KEY,
    case_id INTEGER,
    agent TEXT NOT NULL,
    question TEXT DEFAULT '',
    status TEXT NOT NULL,
    prompt_tokens INTEGER DEFAULT 0,
    output_tokens INTEGER DEFAULT 0,
    budget_tokens INTEGER DEFAULT 0,
    latency REAL DEFAULT 0,
    error TEXT DEFAULT '',
    output TEXT DEFAULT '{}',
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ai_runs_case ON ai_runs(case_id, created);

CREATE TABLE IF NOT EXISTS ai_agent_events(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    agent TEXT NOT NULL,
    event TEXT NOT NULL,
    payload TEXT DEFAULT '{}',
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ai_agent_events_run ON ai_agent_events(run_id, seq);

CREATE TABLE IF NOT EXISTS model_registry(
    id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    meta TEXT DEFAULT '{}',
    created REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS rag_chunks(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    evidence_id TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    text TEXT NOT NULL,
    source TEXT DEFAULT '',
    entities TEXT DEFAULT '[]',
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS rag_chunks_case ON rag_chunks(case_id, evidence_id);
CREATE INDEX IF NOT EXISTS rag_chunks_evidence ON rag_chunks(evidence_id);

CREATE TABLE IF NOT EXISTS documents(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    entity_id TEXT,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    kind TEXT NOT NULL,
    size INTEGER NOT NULL,
    metadata TEXT DEFAULT '{}',
    extracted TEXT DEFAULT '',
    warnings TEXT DEFAULT '[]',
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS documents_case ON documents(case_id, created);

CREATE TABLE IF NOT EXISTS evaluation_runs(
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    dataset TEXT DEFAULT '',
    metrics TEXT NOT NULL,
    config TEXT DEFAULT '{}',
    duration REAL DEFAULT 0,
    created REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS retention_policies(
    case_id INTEGER PRIMARY KEY,
    purpose TEXT DEFAULT '',
    legal_basis TEXT DEFAULT '',
    scope TEXT DEFAULT '',
    justification TEXT DEFAULT '',
    data_categories TEXT DEFAULT '[]',
    sensitivity TEXT DEFAULT 'standard',
    retention_days INTEGER DEFAULT 365,
    restrictions TEXT DEFAULT '[]',
    review_status TEXT DEFAULT 'pending',
    created REAL,
    updated REAL
);

CREATE TABLE IF NOT EXISTS case_access_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS case_access_case ON case_access_log(case_id, created);

CREATE TABLE IF NOT EXISTS audit_events(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    target TEXT DEFAULT '',
    detail TEXT DEFAULT '{}',
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS audit_events_case ON audit_events(case_id, created);
"""


def apply_schema_v4(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_V4)


def jdump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def jload(value: Any, default: Any = None) -> Any:
    if value is None or value == "":
        return default if default is not None else {}
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default if default is not None else {}


def now() -> float:
    return time.time()


def new_id() -> str:
    return str(uuid.uuid4())


def rows(conn: sqlite3.Connection, sql: str, params: Iterable[Any] = ()) -> list[dict]:
    return [dict(r) for r in conn.execute(sql, tuple(params)).fetchall()]


def one(conn: sqlite3.Connection, sql: str, params: Iterable[Any] = ()) -> dict | None:
    row = conn.execute(sql, tuple(params)).fetchone()
    return dict(row) if row else None


def log_audit(
    conn: sqlite3.Connection,
    *,
    case_id: int | None,
    actor: str,
    action: str,
    target: str = "",
    detail: Any = None,
) -> None:
    conn.execute(
        "INSERT INTO audit_events(case_id, actor, action, target, detail, created) VALUES(?,?,?,?,?,?)",
        (case_id, actor[:120], action[:120], target[:500], jdump(detail or {}), now()),
    )
