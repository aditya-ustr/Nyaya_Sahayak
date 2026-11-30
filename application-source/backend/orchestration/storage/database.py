"""SQLite persistence for the court case registry and the audit log."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB = Path(__file__).resolve().parents[3] / "outputs" / "nyay_sahayak.db"
DB_PATH = Path(os.getenv("NYAY_DB_PATH", str(DEFAULT_DB)))

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    case_number TEXT,
    case_type TEXT NOT NULL,
    court TEXT,
    stage TEXT NOT NULL DEFAULT 'Filing',
    filing_date TEXT,
    next_hearing TEXT,
    prior_adjournments INTEGER NOT NULL DEFAULT 0,
    documents_present TEXT NOT NULL DEFAULT '[]',
    not_applicable TEXT NOT NULL DEFAULT '[]',
    procedural_done TEXT NOT NULL DEFAULT '[]',
    dates TEXT NOT NULL DEFAULT '{}',
    readiness_score REAL,
    adjournment_risk REAL,
    notes TEXT,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    persona TEXT,
    method TEXT NOT NULL,
    path TEXT NOT NULL,
    status INTEGER NOT NULL,
    duration_ms INTEGER NOT NULL,
    redactions INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_audit_at ON audit_log(at);
"""

_JSON_FIELDS = ("documents_present", "not_applicable", "procedural_done", "dates")
_lock = threading.RLock()
_initialised: set[str] = set()


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@contextmanager
def connect(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    db_path = Path(path or DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, timeout=10, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    try:
        with _lock:
            if str(db_path) not in _initialised:
                connection.executescript(_SCHEMA)
                _initialised.add(str(db_path))
        yield connection
        connection.commit()
    finally:
        connection.close()


def row_to_case(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    for field in _JSON_FIELDS:
        data[field] = json.loads(data.get(field) or ("{}" if field == "dates" else "[]"))
    data["is_sample"] = bool(data["is_sample"])
    return data


def encode_case(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    for field in _JSON_FIELDS:
        if field in out and not isinstance(out[field], str):
            out[field] = json.dumps(out[field])
    return out


def record_audit(persona: str | None, method: str, path: str, status: int, duration_ms: int,
                 redactions: int = 0) -> None:
    try:
        with connect() as db:
            db.execute(
                "INSERT INTO audit_log (at, persona, method, path, status, duration_ms, redactions) VALUES (?,?,?,?,?,?,?)",
                (now_iso(), persona, method, path, status, duration_ms, redactions),
            )
    except sqlite3.Error:
        pass  # auditing must never break a request


def recent_audit(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as db:
        rows = db.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]
