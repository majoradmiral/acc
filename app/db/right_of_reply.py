"""Persistence for the right-of-reply event log and current-state projection."""
from __future__ import annotations

import json
import sqlite3

from app.domain.right_of_reply import ReplyStatus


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
        """INSERT INTO right_of_reply_events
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
           FROM right_of_reply_events WHERE case_id = ? ORDER BY id""",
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


def save_state(connection: sqlite3.Connection, case_id: str, state: dict) -> None:
    connection.execute(
        """INSERT INTO right_of_reply_state
           (case_id, served_at, due_at, status, extension_count, reply_json,
            reviewed_at, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
           ON CONFLICT(case_id) DO UPDATE SET
             served_at=excluded.served_at,
             due_at=excluded.due_at,
             status=excluded.status,
             extension_count=excluded.extension_count,
             reply_json=excluded.reply_json,
             reviewed_at=excluded.reviewed_at,
             updated_at=excluded.updated_at""",
        (
            case_id,
            state.get("served_at"),
            state.get("due_at"),
            state["status"],
            state.get("extension_count", 0),
            json.dumps(state.get("reply")) if state.get("reply") is not None else None,
            state.get("reviewed_at"),
        ),
    )


def load_state(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM right_of_reply_state WHERE case_id = ?", (case_id,)
    ).fetchone()
    if row is None:
        return None
    return {
        "case_id": row["case_id"],
        "served_at": row["served_at"],
        "due_at": row["due_at"],
        "status": row["status"],
        "extension_count": row["extension_count"],
        "reply": json.loads(row["reply_json"]) if row["reply_json"] else None,
        "reviewed_at": row["reviewed_at"],
    }


def empty_status(case_id: str) -> dict:
    return {
        "case_id": case_id,
        "status": ReplyStatus.AWAITING_SERVICE.value,
        "served_at": None,
        "due_at": None,
        "reply": None,
        "extension_count": 0,
        "reviewed_at": None,
        "events": [],
    }
