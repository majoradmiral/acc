"""Persistence for the ADR terms and breach event log and current-state projection."""
from __future__ import annotations

import json
import sqlite3

from app.domain.adr import AdrStatus


def save_event(
    connection: sqlite3.Connection,
    *,
    case_id: str,
    event_type: str,
    actor_kind: str,
    actor_id: str,
    occurred_at: str,
    due_at: str | None,
    payload: dict,
) -> int:
    cursor = connection.execute(
        """INSERT INTO adr_events
           (case_id, event_type, actor_kind, actor_id, occurred_at, due_at,
            payload_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (case_id, event_type, actor_kind, actor_id, occurred_at, due_at,
         json.dumps(payload)),
    )
    return int(cursor.lastrowid)


def events_for_case(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    rows = connection.execute(
        """SELECT event_type, actor_kind, actor_id, occurred_at, due_at,
                  payload_json, created_at
           FROM adr_events WHERE case_id = ? ORDER BY id""",
        (case_id,),
    ).fetchall()
    return [
        {
            "event_type": row["event_type"],
            "actor": {"kind": row["actor_kind"], "id": row["actor_id"]},
            "occurred_at": row["occurred_at"],
            "due_at": row["due_at"],
            "payload": json.loads(row["payload_json"]),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def save_state(
    connection: sqlite3.Connection,
    case_id: str,
    status: str,
    mediator: dict | None = None,
    terms: dict | None = None,
    breach: dict | None = None,
) -> None:
    connection.execute(
        """INSERT INTO adr_state
           (case_id, status, mediator_json, terms_json, breach_json,
            created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
           ON CONFLICT(case_id) DO UPDATE SET
             status=excluded.status,
             mediator_json=excluded.mediator_json,
             terms_json=excluded.terms_json,
             breach_json=excluded.breach_json,
             updated_at=excluded.updated_at""",
        (
            case_id,
            status,
            json.dumps(mediator) if mediator is not None else None,
            json.dumps(terms) if terms is not None else None,
            json.dumps(breach) if breach is not None else None,
        ),
    )


def load_state(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM adr_state WHERE case_id = ?", (case_id,)
    ).fetchone()
    if row is None:
        return None
    return {
        "case_id": row["case_id"],
        "status": row["status"],
        "mediator": json.loads(row["mediator_json"]) if row["mediator_json"] else None,
        "terms": json.loads(row["terms_json"]) if row["terms_json"] else None,
        "breach": json.loads(row["breach_json"]) if row["breach_json"] else None,
    }


def empty_status(case_id: str) -> dict:
    return {
        "case_id": case_id,
        "status": AdrStatus.AWAITING_MEDIATOR.value,
        "mediator": None,
        "terms": None,
        "breach": None,
        "events": [],
    }
