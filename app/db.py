from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
import threading
import time

from .config import DATA_DIR
from .models import display_label, entity_id, normalize

CURRENT_SCHEMA_VERSION = 4

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version(
    version INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS cases(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    notes TEXT DEFAULT '',
    layout TEXT DEFAULT '{}',
    created REAL,
    updated REAL
);
CREATE TABLE IF NOT EXISTS entities(
    case_id INTEGER,
    id TEXT,
    type TEXT,
    value TEXT,
    attrs TEXT,
    root INTEGER DEFAULT 0,
    pivot INTEGER DEFAULT 1,
    created REAL,
    PRIMARY KEY(case_id, id)
);
CREATE TABLE IF NOT EXISTS edges(
    case_id INTEGER,
    src TEXT,
    dst TEXT,
    label TEXT,
    source TEXT,
    PRIMARY KEY(case_id, src, dst, label)
);
CREATE TABLE IF NOT EXISTS runs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER,
    entity_id TEXT,
    module TEXT,
    status TEXT,
    message TEXT,
    found INTEGER,
    started REAL,
    finished REAL
);
CREATE INDEX IF NOT EXISTS runs_case ON runs(case_id, entity_id);
CREATE TABLE IF NOT EXISTS evidence(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    entity_id TEXT,
    source TEXT NOT NULL,
    method TEXT NOT NULL,
    url TEXT,
    published_at REAL,
    collected_at REAL NOT NULL,
    sha256 TEXT NOT NULL,
    content TEXT NOT NULL,
    transforms TEXT DEFAULT '[]',
    verification TEXT DEFAULT 'unverified',
    confidence REAL DEFAULT 0.5,
    notes TEXT DEFAULT '',
    version INTEGER DEFAULT 1,
    dedup_key TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS evidence_dedup ON evidence(case_id, dedup_key);
CREATE INDEX IF NOT EXISTS evidence_case ON evidence(case_id, collected_at);
CREATE INDEX IF NOT EXISTS evidence_entity ON evidence(case_id, entity_id);
CREATE TABLE IF NOT EXISTS jobs(
    id TEXT PRIMARY KEY,
    case_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    payload TEXT DEFAULT '{}',
    error TEXT DEFAULT '',
    created REAL NOT NULL,
    updated REAL NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS jobs_case ON jobs(case_id, created);
CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status);
CREATE TABLE IF NOT EXISTS job_events(
    job_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    payload TEXT NOT NULL,
    created REAL NOT NULL,
    PRIMARY KEY(job_id, seq),
    FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
);
"""


def merge_attrs(old: dict, new: dict) -> dict:
    out = dict(old)
    for k, v in (new or {}).items():
        if v is None or v == "" or v == [] or v == {}:
            continue
        cur = out.get(k)
        if isinstance(v, list) and isinstance(cur, list):
            seen = {json.dumps(x, sort_keys=True, default=str) for x in cur}
            merged = list(cur)
            for x in v:
                s = json.dumps(x, sort_keys=True, default=str)
                if s not in seen:
                    seen.add(s)
                    merged.append(x)
            out[k] = merged
        elif isinstance(v, dict) and isinstance(cur, dict):
            out[k] = {**cur, **v}
        else:
            out[k] = v
    return out


class DB:
    def __init__(self, path=DATA_DIR / "osint.db"):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False, timeout=30.0)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self._batch_depth = 0
        self.fts_available = False
        with self.lock:
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=NORMAL")
            self.conn.execute("PRAGMA foreign_keys=ON")
            self.conn.execute("PRAGMA busy_timeout=30000")
            self.conn.executescript(SCHEMA)
            self._migrate()
            self.conn.commit()

    def _migrate(self) -> None:
        row = self.conn.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
        if row is None:
            ver = 0
            self.conn.execute("INSERT INTO schema_version(version) VALUES(0)")
        else:
            ver = int(row["version"])

        if ver < 1:
            cols = {r[1] for r in self.conn.execute("PRAGMA table_info(cases)")}
            if "layout" not in cols:
                self.conn.execute("ALTER TABLE cases ADD COLUMN layout TEXT DEFAULT '{}'")
            ver = 1
            self.conn.execute("UPDATE schema_version SET version=?", (ver,))

        if ver < 2:
            self.conn.executescript("""
                CREATE INDEX IF NOT EXISTS entities_case_type ON entities(case_id, type);
                CREATE INDEX IF NOT EXISTS edges_case_src ON edges(case_id, src);
                CREATE INDEX IF NOT EXISTS edges_case_dst ON edges(case_id, dst);
                CREATE INDEX IF NOT EXISTS runs_case_module ON runs(case_id, module, status);
            """)
            ver = 2
            self.conn.execute("UPDATE schema_version SET version=?", (ver,))

        if ver < 3:
            self.conn.executescript("""
                CREATE INDEX IF NOT EXISTS entities_case_created ON entities(case_id, created);
                CREATE INDEX IF NOT EXISTS entities_case_root ON entities(case_id, root);
                CREATE INDEX IF NOT EXISTS runs_module_success ON runs(case_id, module, status, finished);
                CREATE INDEX IF NOT EXISTS evidence_sha ON evidence(case_id, sha256);
                CREATE INDEX IF NOT EXISTS evidence_verification ON evidence(case_id, verification);
            """)
            try:
                self.conn.execute(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS evidence_fts USING fts5("
                    "evidence_id UNINDEXED, content, source, notes, tokenize='unicode61')"
                )
                self.conn.executescript("""
                    CREATE TRIGGER IF NOT EXISTS evidence_ai AFTER INSERT ON evidence BEGIN
                        INSERT INTO evidence_fts(evidence_id, content, source, notes)
                        VALUES (new.id, new.content, new.source, new.notes);
                    END;
                    CREATE TRIGGER IF NOT EXISTS evidence_ad AFTER DELETE ON evidence BEGIN
                        DELETE FROM evidence_fts WHERE evidence_id = old.id;
                    END;
                    CREATE TRIGGER IF NOT EXISTS evidence_au AFTER UPDATE ON evidence BEGIN
                        DELETE FROM evidence_fts WHERE evidence_id = old.id;
                        INSERT INTO evidence_fts(evidence_id, content, source, notes)
                        VALUES (new.id, new.content, new.source, new.notes);
                    END;
                """)
                self.fts_available = True
            except sqlite3.OperationalError:
                self.fts_available = False
            ver = 3
            self.conn.execute("UPDATE schema_version SET version=?", (ver,))

        if ver < 4:
            from .intel_store import apply_schema_v4

            apply_schema_v4(self.conn)
            ver = 4
            self.conn.execute("UPDATE schema_version SET version=?", (ver,))

        if ver >= 3:
            self._ensure_fts()

    def _ensure_fts(self) -> None:
        """Crea/verifica FTS5 de forma idempotente (también tras reinicios)."""
        try:
            self.conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS evidence_fts USING fts5("
                "evidence_id UNINDEXED, content, source, notes, tokenize='unicode61')"
            )
            self.conn.executescript("""
                CREATE TRIGGER IF NOT EXISTS evidence_ai AFTER INSERT ON evidence BEGIN
                    INSERT INTO evidence_fts(evidence_id, content, source, notes)
                    VALUES (new.id, new.content, new.source, new.notes);
                END;
                CREATE TRIGGER IF NOT EXISTS evidence_ad AFTER DELETE ON evidence BEGIN
                    DELETE FROM evidence_fts WHERE evidence_id = old.id;
                END;
                CREATE TRIGGER IF NOT EXISTS evidence_au AFTER UPDATE ON evidence BEGIN
                    DELETE FROM evidence_fts WHERE evidence_id = old.id;
                    INSERT INTO evidence_fts(evidence_id, content, source, notes)
                    VALUES (new.id, new.content, new.source, new.notes);
                END;
            """)
            self.fts_available = True
        except sqlite3.OperationalError:
            self.fts_available = False

    def schema_version(self) -> int:
        with self.lock:
            row = self.conn.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
            return int(row["version"]) if row else 0

    def _commit(self) -> None:
        if self._batch_depth == 0:
            self.conn.commit()

    @contextmanager
    def batch(self):
        """Agrupa múltiples escrituras SQLite en un único commit al salir del bloque."""
        with self.lock:
            self._batch_depth += 1
            try:
                yield
            except Exception:
                self._batch_depth -= 1
                if self._batch_depth == 0:
                    self.conn.rollback()
                raise
            else:
                self._batch_depth -= 1
                if self._batch_depth == 0:
                    self.conn.commit()

    # ---------- casos ----------
    def list_cases(self) -> list[dict]:
        with self.lock:
            rows = self.conn.execute(
                "SELECT c.*, (SELECT COUNT(*) FROM entities e WHERE e.case_id = c.id) AS entities "
                "FROM cases c ORDER BY updated DESC"
            ).fetchall()
        return [{k: v for k, v in dict(r).items() if k != "layout"} for r in rows]

    def create_case(self, name: str) -> dict:
        now = time.time()
        with self.lock:
            cur = self.conn.execute(
                "INSERT INTO cases(name, created, updated) VALUES(?,?,?)", (name.strip() or "Caso sin nombre", now, now)
            )
            self._commit()
        return self.get_case(cur.lastrowid)

    def get_case(self, case_id: int) -> dict | None:
        with self.lock:
            row = self.conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
        if not row:
            return None
        case = dict(row)
        try:
            case["layout"] = json.loads(case.get("layout") or "{}")
        except ValueError:
            case["layout"] = {}
        return case

    def update_case(self, case_id: int, name: str | None = None, notes: str | None = None,
                    layout: dict | None = None) -> dict | None:
        with self.lock:
            if layout is not None:
                self.conn.execute("UPDATE cases SET layout=? WHERE id=?", (json.dumps(layout, ensure_ascii=False), case_id))
            if name is not None:
                self.conn.execute("UPDATE cases SET name=? WHERE id=?", (name.strip() or "Caso sin nombre", case_id))
            if notes is not None:
                self.conn.execute("UPDATE cases SET notes=? WHERE id=?", (notes, case_id))
            self.touch(case_id)
        return self.get_case(case_id)

    def touch(self, case_id: int) -> None:
        with self.lock:
            self.conn.execute("UPDATE cases SET updated=? WHERE id=?", (time.time(), case_id))
            self._commit()

    def delete_case(self, case_id: int) -> None:
        with self.batch():
            for table in ("entities", "edges", "runs", "evidence", "job_events", "jobs"):
                if table == "job_events":
                    self.conn.execute(
                        "DELETE FROM job_events WHERE job_id IN (SELECT id FROM jobs WHERE case_id=?)", (case_id,)
                    )
                else:
                    self.conn.execute(f"DELETE FROM {table} WHERE case_id=?", (case_id,))
            self.conn.execute("DELETE FROM cases WHERE id=?", (case_id,))

    # ---------- entidades ----------
    @staticmethod
    def _entity(row) -> dict:
        attrs = json.loads(row["attrs"] or "{}") if isinstance(row["attrs"], str) else (row["attrs"] or {})
        return {
            "id": row["id"],
            "type": row["type"],
            "value": row["value"],
            "attrs": attrs,
            "root": bool(row["root"]),
            "pivot": bool(row["pivot"]),
            "created": row["created"] if "created" in row.keys() else None,
            "label": display_label(row["type"], row["value"], attrs),
        }

    def get_entity(self, case_id: int, eid: str) -> dict | None:
        with self.lock:
            row = self.conn.execute("SELECT * FROM entities WHERE case_id=? AND id=?", (case_id, eid)).fetchone()
        return self._entity(row) if row else None

    def upsert_entity(
        self, case_id: int, etype: str, value: str, attrs: dict | None = None, root: bool = False, pivot: bool = True
    ) -> tuple[dict, bool]:
        value = normalize(etype, value)
        eid = entity_id(etype, value)
        with self.lock:
            row = self.conn.execute("SELECT * FROM entities WHERE case_id=? AND id=?", (case_id, eid)).fetchone()
            if row:
                merged = merge_attrs(json.loads(row["attrs"] or "{}"), attrs or {})
                new_root = max(int(row["root"]), int(root))
                new_pivot = max(int(row["pivot"]), int(pivot))
                self.conn.execute(
                    "UPDATE entities SET attrs=?, root=?, pivot=? WHERE case_id=? AND id=?",
                    (json.dumps(merged, ensure_ascii=False), new_root, new_pivot, case_id, eid),
                )
                created = False
            else:
                merged = dict(attrs or {})
                new_root = int(root)
                new_pivot = int(pivot)
                self.conn.execute(
                    "INSERT INTO entities(case_id, id, type, value, attrs, root, pivot, created) VALUES(?,?,?,?,?,?,?,?)",
                    (case_id, eid, etype, value, json.dumps(merged, ensure_ascii=False), new_root, new_pivot, time.time()),
                )
                created = True
            self._commit()
        ent = {
            "id": eid,
            "type": etype,
            "value": value,
            "attrs": merged,
            "root": bool(new_root),
            "pivot": bool(new_pivot),
            "label": display_label(etype, value, merged),
        }
        return ent, created

    def update_attrs(self, case_id: int, eid: str, attrs: dict, replace: bool = False) -> dict | None:
        """Fusiona atributos; con replace=True las claves dadas se sobrescriben (o se borran si valen None)."""
        with self.lock:
            row = self.conn.execute("SELECT * FROM entities WHERE case_id=? AND id=?", (case_id, eid)).fetchone()
            if not row:
                return None
            current = json.loads(row["attrs"] or "{}")
            if replace:
                merged = dict(current)
                for k, v in attrs.items():
                    if v is None:
                        merged.pop(k, None)
                    else:
                        merged[k] = v
            else:
                merged = merge_attrs(current, attrs)
            self.conn.execute(
                "UPDATE entities SET attrs=? WHERE case_id=? AND id=?", (json.dumps(merged, ensure_ascii=False), case_id, eid)
            )
            self._commit()
        return {
            "id": row["id"],
            "type": row["type"],
            "value": row["value"],
            "attrs": merged,
            "root": bool(row["root"]),
            "pivot": bool(row["pivot"]),
            "label": display_label(row["type"], row["value"], merged),
        }

    def delete_entity(self, case_id: int, eid: str) -> None:
        with self.batch():
            self.conn.execute("DELETE FROM entities WHERE case_id=? AND id=?", (case_id, eid))
            self.conn.execute("DELETE FROM edges WHERE case_id=? AND (src=? OR dst=?)", (case_id, eid, eid))
            self.conn.execute("DELETE FROM runs WHERE case_id=? AND entity_id=?", (case_id, eid))

    def delete_entities(self, case_id: int, ids: list[str]) -> int:
        if not ids:
            return 0
        n = 0
        with self.batch():
            for i in range(0, len(ids), 400):
                chunk = ids[i:i + 400]
                ph = ",".join("?" for _ in chunk)
                n += self.conn.execute(f"DELETE FROM entities WHERE case_id=? AND id IN ({ph})", (case_id, *chunk)).rowcount
                self.conn.execute(
                    f"DELETE FROM edges WHERE case_id=? AND (src IN ({ph}) OR dst IN ({ph}))",
                    (case_id, *chunk, *chunk),
                )
                self.conn.execute(f"DELETE FROM runs WHERE case_id=? AND entity_id IN ({ph})", (case_id, *chunk))
        return n

    # ---------- relaciones y ejecuciones ----------
    def add_edge(self, case_id: int, src: str, dst: str, label: str, source: str) -> bool:
        with self.lock:
            cur = self.conn.execute(
                "INSERT OR IGNORE INTO edges(case_id, src, dst, label, source) VALUES(?,?,?,?,?)",
                (case_id, src, dst, label, source),
            )
            self._commit()
        return cur.rowcount > 0

    def delete_edge(self, case_id: int, src: str, dst: str, label: str) -> bool:
        with self.lock:
            cur = self.conn.execute("DELETE FROM edges WHERE case_id=? AND src=? AND dst=? AND label=?",
                                    (case_id, src, dst, label))
            self._commit()
        return cur.rowcount > 0

    def add_run(self, case_id: int, eid: str, module: str, status: str, message: str, found: int, started: float) -> dict:
        now = time.time()
        with self.lock:
            cur = self.conn.execute(
                "INSERT INTO runs(case_id, entity_id, module, status, message, found, started, finished) VALUES(?,?,?,?,?,?,?,?)",
                (case_id, eid, module, status, message, found, started, now),
            )
            self._commit()
            rid = cur.lastrowid
        return {
            "id": rid,
            "case_id": case_id,
            "entity_id": eid,
            "module": module,
            "status": status,
            "message": message,
            "found": found,
            "started": started,
            "finished": now,
        }

    def completed_modules(self, case_id: int, eid: str, statuses: tuple[str, ...] = ("ok", "empty")) -> set[str]:
        """Consultas puntuales (D4): devuelve los módulos ya ejecutados sobre una entidad."""
        ph = ",".join("?" for _ in statuses)
        with self.lock:
            rows = self.conn.execute(
                f"SELECT DISTINCT module FROM runs WHERE case_id=? AND entity_id=? AND status IN ({ph})",
                (case_id, eid, *statuses),
            ).fetchall()
        return {r["module"] for r in rows}

    def entities_without_run(
        self, case_id: int, module: str, statuses: tuple[str, ...] = ("ok", "empty", "skipped")
    ) -> list[dict]:
        """Consultas puntuales (D4): entidades del caso que aún no ejecutaron el módulo dado."""
        ph = ",".join("?" for _ in statuses)
        with self.lock:
            rows = self.conn.execute(
                f"SELECT * FROM entities WHERE case_id=? AND id NOT IN ("
                f"SELECT entity_id FROM runs WHERE case_id=? AND module=? AND status IN ({ph})"
                f") ORDER BY created",
                (case_id, case_id, module, *statuses),
            ).fetchall()
        return [self._entity(r) for r in rows]

    def graph(self, case_id: int) -> dict:
        with self.lock:
            ents = self.conn.execute("SELECT * FROM entities WHERE case_id=? ORDER BY created", (case_id,)).fetchall()
            edges = self.conn.execute("SELECT src, dst, label, source FROM edges WHERE case_id=?", (case_id,)).fetchall()
            runs = self.conn.execute("SELECT * FROM runs WHERE case_id=? ORDER BY id", (case_id,)).fetchall()
        return {
            "entities": [self._entity(r) for r in ents],
            "edges": [dict(r) for r in edges],
            "runs": [dict(r) for r in runs],
        }

    # ---------- jobs persistentes ----------
    def create_job(self, job_id: str, case_id: int, kind: str, payload: dict | None = None) -> dict:
        now = time.time()
        with self.lock:
            self.conn.execute(
                "INSERT INTO jobs(id, case_id, kind, status, payload, error, created, updated) "
                "VALUES(?,?,?,?,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET case_id=excluded.case_id, kind=excluded.kind, "
                "status=excluded.status, payload=excluded.payload, error='', updated=excluded.updated",
                (job_id, case_id, kind, "running", json.dumps(payload or {}, ensure_ascii=False), "", now, now),
            )
            self._commit()
        return self.get_job(job_id)

    def get_job(self, job_id: str) -> dict | None:
        with self.lock:
            row = self.conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row:
            return None
        job = dict(row)
        try:
            job["payload"] = json.loads(job.get("payload") or "{}")
        except ValueError:
            job["payload"] = {}
        return job

    def set_job_status(self, job_id: str, status: str, error: str = "") -> None:
        with self.lock:
            self.conn.execute(
                "UPDATE jobs SET status=?, error=?, updated=? WHERE id=?",
                (status, str(error)[:1000], time.time(), job_id),
            )
            self._commit()

    def add_job_event(self, job_id: str, seq: int, payload: dict) -> None:
        with self.lock:
            self.conn.execute(
                "INSERT OR REPLACE INTO job_events(job_id, seq, payload, created) VALUES(?,?,?,?)",
                (job_id, seq, json.dumps(payload, ensure_ascii=False, default=str), time.time()),
            )
            self._commit()

    def get_job_events(self, job_id: str, after_seq: int = -1) -> list[dict]:
        with self.lock:
            rows = self.conn.execute(
                "SELECT seq, payload, created FROM job_events WHERE job_id=? AND seq>? ORDER BY seq",
                (job_id, after_seq),
            ).fetchall()
        out = []
        for row in rows:
            try:
                payload = json.loads(row["payload"])
            except ValueError:
                payload = {}
            out.append({"seq": row["seq"], "payload": payload, "created": row["created"]})
        return out

    def list_jobs(self, case_id: int | None = None, limit: int = 100) -> list[dict]:
        with self.lock:
            if case_id is None:
                rows = self.conn.execute("SELECT * FROM jobs ORDER BY created DESC LIMIT ?", (limit,)).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT * FROM jobs WHERE case_id=? ORDER BY created DESC LIMIT ?", (case_id, limit)
                ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            try:
                item["payload"] = json.loads(item.get("payload") or "{}")
            except ValueError:
                item["payload"] = {}
            item["events"] = self.get_job_events(item["id"])
            out.append(item)
        return out

    def recover_interrupted_jobs(self) -> int:
        """Marca jobs que quedaron 'running' tras un reinicio. Devuelve cuántos."""
        with self.lock:
            cur = self.conn.execute(
                "UPDATE jobs SET status='interrupted', error='Proceso reiniciado', updated=? WHERE status='running'",
                (time.time(),),
            )
            self._commit()
            return cur.rowcount

    # ---------- evidencias ----------
    @staticmethod
    def _evidence(row) -> dict:
        item = dict(row)
        try:
            item["transforms"] = json.loads(item.get("transforms") or "[]")
        except ValueError:
            item["transforms"] = []
        return item

    def insert_evidence(self, record: dict) -> tuple[dict, bool]:
        """Inserta una evidencia append-only. Devuelve (registro, creada)."""
        with self.lock:
            existing = self.conn.execute(
                "SELECT * FROM evidence WHERE case_id=? AND dedup_key=?",
                (record["case_id"], record["dedup_key"]),
            ).fetchone()
            if existing:
                return self._evidence(existing), False
            self.conn.execute(
                "INSERT INTO evidence(id, case_id, entity_id, source, method, url, published_at, collected_at, "
                "sha256, content, transforms, verification, confidence, notes, version, dedup_key) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    record["id"], record["case_id"], record.get("entity_id"), record["source"], record["method"],
                    record.get("url"), record.get("published_at"), record["collected_at"], record["sha256"],
                    record["content"], json.dumps(record.get("transforms") or [], ensure_ascii=False),
                    record.get("verification", "unverified"), float(record.get("confidence", 0.5)),
                    record.get("notes", ""), int(record.get("version", 1)), record["dedup_key"],
                ),
            )
            self._commit()
            row = self.conn.execute("SELECT * FROM evidence WHERE id=?", (record["id"],)).fetchone()
        return self._evidence(row), True

    def get_evidence(self, evidence_id: str) -> dict | None:
        with self.lock:
            row = self.conn.execute("SELECT * FROM evidence WHERE id=?", (evidence_id,)).fetchone()
        return self._evidence(row) if row else None

    def list_evidence(
        self,
        case_id: int,
        *,
        q: str | None = None,
        verification: str | None = None,
        entity_id: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[dict]:
        limit = max(1, min(int(limit), 1000))
        offset = max(0, int(offset))
        params: list = []
        sql = "SELECT e.* FROM evidence e"
        where = ["e.case_id=?"]
        params.append(case_id)
        if q:
            if self.fts_available:
                safe_terms = " ".join(f'"{t}"' for t in q.replace('"', " ").split() if t)
                if safe_terms:
                    sql += " JOIN evidence_fts f ON f.evidence_id = e.id"
                    where.append("evidence_fts MATCH ?")
                    params.append(safe_terms)
            else:
                where.append("(e.content LIKE ? OR e.notes LIKE ? OR e.source LIKE ?)")
                params.extend([f"%{q}%"] * 3)
        if verification:
            where.append("e.verification=?")
            params.append(verification)
        if entity_id:
            where.append("e.entity_id=?")
            params.append(entity_id)
        sql += " WHERE " + " AND ".join(where) + " ORDER BY e.collected_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        with self.lock:
            rows = self.conn.execute(sql, tuple(params)).fetchall()
        return [self._evidence(r) for r in rows]

    def update_evidence_meta(self, evidence_id: str, *, verification: str | None = None,
                             confidence: float | None = None, notes: str | None = None) -> dict | None:
        fields, params = [], []
        if verification is not None:
            fields.append("verification=?")
            params.append(verification)
        if confidence is not None:
            fields.append("confidence=?")
            params.append(max(0.0, min(1.0, float(confidence))))
        if notes is not None:
            fields.append("notes=?")
            params.append(str(notes)[:10000])
        if not fields:
            return self.get_evidence(evidence_id)
        params.append(evidence_id)
        with self.lock:
            self.conn.execute(f"UPDATE evidence SET {', '.join(fields)} WHERE id=?", tuple(params))
            self._commit()
        return self.get_evidence(evidence_id)

    def evidence_version(self, case_id: int, entity_id: str | None, source: str, method: str) -> int:
        with self.lock:
            row = self.conn.execute(
                "SELECT COUNT(*) AS n FROM evidence WHERE case_id=? AND COALESCE(entity_id,'')=? AND source=? AND method=?",
                (case_id, entity_id or "", source, method),
            ).fetchone()
        return int(row["n"]) + 1

    def evidence_ids_by_entity(self, case_id: int) -> dict[str, list[str]]:
        with self.lock:
            rows = self.conn.execute(
                "SELECT entity_id, id FROM evidence WHERE case_id=? AND entity_id IS NOT NULL ORDER BY collected_at DESC",
                (case_id,),
            ).fetchall()
        out: dict[str, list[str]] = {}
        for row in rows:
            bucket = out.setdefault(row["entity_id"], [])
            if len(bucket) < 5:
                bucket.append(row["id"])
        return out

    def evidence_stats(self, case_id: int) -> dict:
        with self.lock:
            rows = self.conn.execute(
                "SELECT verification, COUNT(*) AS n FROM evidence WHERE case_id=? GROUP BY verification",
                (case_id,),
            ).fetchall()
            total = self.conn.execute("SELECT COUNT(*) AS n FROM evidence WHERE case_id=?", (case_id,)).fetchone()["n"]
        by_verification = {r["verification"]: r["n"] for r in rows}
        return {"total": total, "by_verification": by_verification}

    # ---------- estadísticas / mantenimiento ----------
    def case_counts(self, case_id: int) -> dict:
        with self.lock:
            entities = self.conn.execute("SELECT COUNT(*) AS n FROM entities WHERE case_id=?", (case_id,)).fetchone()["n"]
            edges = self.conn.execute("SELECT COUNT(*) AS n FROM edges WHERE case_id=?", (case_id,)).fetchone()["n"]
            evidence = self.conn.execute("SELECT COUNT(*) AS n FROM evidence WHERE case_id=?", (case_id,)).fetchone()["n"]
            jobs = self.conn.execute("SELECT COUNT(*) AS n FROM jobs WHERE case_id=?", (case_id,)).fetchone()["n"]
            runs = self.conn.execute("SELECT COUNT(*) AS n FROM runs WHERE case_id=?", (case_id,)).fetchone()["n"]
            types = self.conn.execute(
                "SELECT type, COUNT(*) AS n FROM entities WHERE case_id=? GROUP BY type ORDER BY n DESC",
                (case_id,),
            ).fetchall()
            roots = self.conn.execute(
                "SELECT COUNT(*) AS n FROM entities WHERE case_id=? AND root=1", (case_id,)
            ).fetchone()["n"]
            evidence_bytes = self.conn.execute(
                "SELECT COALESCE(SUM(LENGTH(content)),0) AS n FROM evidence WHERE case_id=?", (case_id,)
            ).fetchone()["n"]
        return {
            "entities": entities,
            "edges": edges,
            "evidence": evidence,
            "jobs": jobs,
            "runs": runs,
            "roots": roots,
            "evidence_bytes": evidence_bytes,
            "by_type": {r["type"]: r["n"] for r in types},
        }

    def recent_runs(self, case_id: int, limit: int = 15) -> list[dict]:
        with self.lock:
            rows = self.conn.execute(
                "SELECT * FROM runs WHERE case_id=? ORDER BY id DESC LIMIT ?", (case_id, max(1, min(limit, 100)))
            ).fetchall()
        return [dict(r) for r in rows]

    def run_stats(self, case_id: int) -> dict:
        with self.lock:
            rows = self.conn.execute(
                "SELECT status, COUNT(*) AS n FROM runs WHERE case_id=? GROUP BY status", (case_id,)
            ).fetchall()
        return {r["status"]: r["n"] for r in rows}

    def module_stats(self, case_id: int) -> list[dict]:
        with self.lock:
            rows = self.conn.execute(
                "SELECT module, status, COUNT(*) AS n, MAX(finished) AS last "
                "FROM runs WHERE case_id=? GROUP BY module, status ORDER BY module",
                (case_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def latest_module_runs(self) -> dict[str, dict]:
        with self.lock:
            rows = self.conn.execute(
                "SELECT r.module, r.status, r.message, r.finished, r.case_id FROM runs r "
                "JOIN (SELECT module, MAX(id) AS max_id FROM runs GROUP BY module) m ON m.max_id = r.id"
            ).fetchall()
        return {
            r["module"]: {
                "status": r["status"], "message": r["message"], "finished": r["finished"], "case_id": r["case_id"],
            }
            for r in rows
        }

    def backup_to(self, destination) -> str:
        """Copia consistente usando la API de backup de SQLite (compatible con WAL)."""
        dest = Path(destination)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with self.lock:
            target = sqlite3.connect(dest)
            try:
                self.conn.backup(target)
            finally:
                target.close()
        return str(dest)

    def checkpoint(self) -> None:
        with self.lock:
            self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self.conn.execute("PRAGMA optimize")

    def table_counts(self) -> dict:
        with self.lock:
            return {
                table: self.conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"]
                for table in ("cases", "entities", "edges", "runs", "evidence", "jobs")
            }


db = DB()
