"""Persistence for structured sanctions recorded after a tribunal ruling."""
from __future__ import annotations

import sqlite3


def save_sanction(
    connection: sqlite3.Connection, case_id: str, sanction: dict
) -> int:
    cursor = connection.execute(
        """INSERT INTO sanctions
           (case_id, kind, provision_label, summary, amount, duration_days,
            imposed_by, imposed_at, ruling_reference, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (
            case_id,
            sanction["kind"],
            sanction["provision_label"],
            sanction["summary"],
            sanction.get("amount"),
            sanction.get("duration_days"),
            sanction["imposed_by"],
            sanction["imposed_at"],
            sanction["ruling_reference"],
        ),
    )
    return int(cursor.lastrowid)


def sanctions_for_case(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM sanctions WHERE case_id = ? ORDER BY id", (case_id,)
    ).fetchall()
    return [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "kind": row["kind"],
            "summary": row["summary"],
            "amount": row["amount"],
            "duration_days": row["duration_days"],
            "imposed_by": row["imposed_by"],
            "imposed_at": row["imposed_at"],
            "ruling_reference": row["ruling_reference"],
            "provision_label": row["provision_label"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
