"""SQLite persistence for cases, evidence, ledger entries, and integration events."""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from app.ledger import Direction, Entry
from app.state_machine import Case, Role, State


SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    flags_json TEXT NOT NULL,
    audit_json TEXT NOT NULL,
    deadlines_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    size INTEGER NOT NULL,
    uploaded_at TEXT NOT NULL,
    uploaded_by TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    tx_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    direction TEXT NOT NULL,
    description TEXT NOT NULL,
    source_evidence_id TEXT NOT NULL,
    source_page INTEGER,
    ocr_confidence REAL,
    human_verified INTEGER NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS integration_outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    adapter TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    emitted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS ocr_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    engine TEXT NOT NULL,
    status TEXT NOT NULL,
    full_text TEXT,
    masked_text TEXT,
    average_confidence REAL,
    below_threshold INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);
"""


def connect(database: str = "acc.db") -> sqlite3.Connection:
    Path(database).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    return connection


def save_case(connection: sqlite3.Connection, case: Case) -> None:
    deadlines = {name: value.isoformat() for name, value in case.deadlines.items()}
    connection.execute(
        """INSERT INTO cases (id, state, flags_json, audit_json, deadlines_json)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET
             state=excluded.state,
             flags_json=excluded.flags_json,
             audit_json=excluded.audit_json,
             deadlines_json=excluded.deadlines_json""",
        (case.id, case.state.value, json.dumps(sorted(case.flags)),
         json.dumps(case.audit), json.dumps(deadlines)),
    )
    connection.commit()


def load_case(connection: sqlite3.Connection, case_id: str) -> Case | None:
    row = connection.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    if row is None:
        return None
    deadlines = {
        name: datetime.fromisoformat(value)
        for name, value in json.loads(row["deadlines_json"]).items()
    }
    return Case(
        id=row["id"],
        state=State(row["state"]),
        flags=set(json.loads(row["flags_json"])),
        audit=json.loads(row["audit_json"]),
        deadlines=deadlines,
    )


def add_ledger_entry(connection: sqlite3.Connection, case_id: str, entry: Entry) -> None:
    connection.execute(
        """INSERT INTO ledger_entries
           (case_id, tx_date, amount, direction, description, source_evidence_id,
            source_page, ocr_confidence, human_verified)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (case_id, entry.tx_date.isoformat(), str(entry.amount),
         entry.direction.value, entry.description, entry.source_evidence_id,
         entry.source_page, entry.ocr_confidence, int(entry.human_verified)),
    )
    connection.commit()


def ledger_entries(connection: sqlite3.Connection, case_id: str) -> list[Entry]:
    rows = connection.execute(
        "SELECT * FROM ledger_entries WHERE case_id = ? ORDER BY id", (case_id,)
    ).fetchall()
    return [
        Entry(
            tx_date=date.fromisoformat(row["tx_date"]),
            amount=Decimal(row["amount"]),
            direction=Direction(row["direction"]),
            description=row["description"],
            source_evidence_id=row["source_evidence_id"],
            source_page=row["source_page"],
            ocr_confidence=row["ocr_confidence"],
            human_verified=bool(row["human_verified"]),
        )
        for row in rows
    ]


def verify_ledger_entry(
    connection: sqlite3.Connection,
    case_id: str,
    source_evidence_id: str,
    human_verified: bool = True,
) -> bool:
    cursor = connection.execute(
        """UPDATE ledger_entries
           SET human_verified = ?
           WHERE case_id = ? AND source_evidence_id = ?""",
        (int(human_verified), case_id, source_evidence_id),
    )
    connection.commit()
    return cursor.rowcount > 0


def enqueue_outbox(
    connection: sqlite3.Connection,
    case_id: str,
    adapter: str,
    event_type: str,
    payload: dict,
) -> int:
    cursor = connection.execute(
        """INSERT INTO integration_outbox
           (case_id, adapter, event_type, payload_json, emitted, created_at)
           VALUES (?, ?, ?, ?, 0, ?)""",
        (case_id, adapter, event_type, json.dumps(payload),
         datetime.now().isoformat()),
    )
    connection.commit()
    return int(cursor.lastrowid)


def save_ocr_job(
    connection: sqlite3.Connection,
    case_id: str,
    evidence_id: str,
    engine: str,
    status: str,
    full_text: str | None,
    masked_text: str | None,
    average_confidence: float | None,
    below_threshold: bool,
) -> int:
    cursor = connection.execute(
        """INSERT INTO ocr_jobs
           (case_id, evidence_id, engine, status, full_text, masked_text,
            average_confidence, below_threshold, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (case_id, evidence_id, engine, status, full_text, masked_text,
         average_confidence, int(below_threshold),
         datetime.now().isoformat()),
    )
    connection.commit()
    return int(cursor.lastrowid)


def get_ocr_job(connection: sqlite3.Connection, job_id: int) -> dict | None:
    row = connection.execute(
        "SELECT * FROM ocr_jobs WHERE id = ?", (job_id,)
    ).fetchone()
    return dict(row) if row is not None else None


def ocr_jobs_for_case(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM ocr_jobs WHERE case_id = ? ORDER BY id", (case_id,)
    ).fetchall()
    return [dict(row) for row in rows]
