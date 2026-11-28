"""Persistence for jurisdiction screening decision records."""
from __future__ import annotations

import json
import sqlite3


def save_decision(
    connection: sqlite3.Connection, *, case_id: str, decision: dict
) -> int:
    cursor = connection.execute(
        """INSERT INTO jurisdiction_decisions
           (case_id, outcome, rationale, checked_by, checked_at, legal_basis,
            checks_json, referral_body, actor_id, actor_role, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (
            case_id,
            decision["outcome"],
            decision["rationale"],
            decision["checked_by"],
            decision["checked_at"],
            decision["legal_basis"],
            json.dumps(decision["checks"]),
            decision.get("referral_body"),
            decision["actor_id"],
            decision["actor_role"],
        ),
    )
    return int(cursor.lastrowid)


def _as_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "case_id": row["case_id"],
        "outcome": row["outcome"],
        "rationale": row["rationale"],
        "checked_by": row["checked_by"],
        "checked_at": row["checked_at"],
        "legal_basis": row["legal_basis"],
        "checks": json.loads(row["checks_json"]),
        "referral_body": row["referral_body"],
        "actor_id": row["actor_id"],
        "actor_role": row["actor_role"],
        "created_at": row["created_at"],
    }


def decisions_for_case(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    rows = connection.execute(
        """SELECT * FROM jurisdiction_decisions
           WHERE case_id = ? ORDER BY id""",
        (case_id,),
    ).fetchall()
    return [_as_dict(row) for row in rows]


def latest_decision(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        """SELECT * FROM jurisdiction_decisions
           WHERE case_id = ? ORDER BY id DESC LIMIT 1""",
        (case_id,),
    ).fetchone()
    return _as_dict(row) if row is not None else None


def empty_status(case_id: str) -> dict:
    return {"case_id": case_id, "decision": None, "decisions": []}
