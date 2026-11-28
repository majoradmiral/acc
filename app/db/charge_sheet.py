"""Persistence for charge-sheet drafts (Plane A case artifact)."""
from __future__ import annotations

import json
import sqlite3


def save_draft(connection: sqlite3.Connection, case_id: str, draft: dict) -> int:
    cursor = connection.execute(
        """INSERT INTO charge_sheet_drafts
           (case_id, status, counts_json, prepared_by, prepared_at, notes,
            created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
           ON CONFLICT(case_id) DO UPDATE SET
             status=excluded.status,
             counts_json=excluded.counts_json,
             prepared_by=excluded.prepared_by,
             prepared_at=excluded.prepared_at,
             notes=excluded.notes,
             updated_at=excluded.updated_at""",
        (
            case_id,
            draft["status"],
            json.dumps(draft["counts"]),
            draft["prepared_by"],
            draft["prepared_at"],
            draft.get("notes"),
        ),
    )
    return int(cursor.lastrowid)


def _as_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "case_id": row["case_id"],
        "status": row["status"],
        "counts": json.loads(row["counts_json"]),
        "prepared_by": row["prepared_by"],
        "prepared_at": row["prepared_at"],
        "notes": row["notes"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def load_draft(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM charge_sheet_drafts WHERE case_id = ?", (case_id,)
    ).fetchone()
    return _as_dict(row) if row is not None else None


def empty_status(case_id: str) -> dict:
    return {"case_id": case_id, "draft": None}
