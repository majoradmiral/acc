"""Persistence for investigation findings and no-case decisions (Plane A)."""
from __future__ import annotations

import json
import sqlite3

from app.domain.investigation import NO_CASE_OUTCOME


def save_finding(
    connection: sqlite3.Connection, case_id: str, record: dict
) -> int:
    cursor = connection.execute(
        """INSERT INTO investigation_findings
           (case_id, outcome, outcome_label, summary, evidence_refs_json,
            prepared_by, prepared_at, actor_id, actor_role, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (
            case_id,
            record["outcome"],
            record["outcome_label"],
            record["summary"],
            json.dumps(record["evidence_refs"]),
            record["prepared_by"],
            record["prepared_at"],
            record["actor_id"],
            record["actor_role"],
        ),
    )
    return int(cursor.lastrowid)


def load_finding(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM investigation_findings WHERE case_id = ?", (case_id,)
    ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "outcome": row["outcome"],
        "outcome_label": row["outcome_label"],
        "summary": row["summary"],
        "evidence_refs": json.loads(row["evidence_refs_json"]),
        "prepared_by": row["prepared_by"],
        "prepared_at": row["prepared_at"],
        "actor_id": row["actor_id"],
        "actor_role": row["actor_role"],
        "created_at": row["created_at"],
    }


def save_no_case(
    connection: sqlite3.Connection, case_id: str, record: dict
) -> int:
    cursor = connection.execute(
        """INSERT INTO no_case_decisions
           (case_id, rationale, grounds_json, decided_by, decided_at,
            actor_id, actor_role, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (
            case_id,
            record["rationale"],
            json.dumps(record["grounds"]),
            record["decided_by"],
            record["decided_at"],
            record["actor_id"],
            record["actor_role"],
        ),
    )
    return int(cursor.lastrowid)


def load_no_case(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM no_case_decisions WHERE case_id = ?", (case_id,)
    ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "rationale": row["rationale"],
        "grounds": json.loads(row["grounds_json"]),
        "decided_by": row["decided_by"],
        "decided_at": row["decided_at"],
        "actor_id": row["actor_id"],
        "actor_role": row["actor_role"],
        "created_at": row["created_at"],
    }


def has_no_case(connection: sqlite3.Connection, case_id: str) -> bool:
    """True when a no-case decision has been recorded for the case."""
    return load_no_case(connection, case_id) is not None


def is_no_case_finding(connection: sqlite3.Connection, case_id: str) -> bool:
    finding = load_finding(connection, case_id)
    return finding is not None and finding["outcome"] == NO_CASE_OUTCOME
