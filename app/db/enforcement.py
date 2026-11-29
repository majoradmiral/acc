"""Persistence for recovery records and contempt referrals (Plane A artifacts)."""
from __future__ import annotations

import json
import sqlite3


def save_recovery(
    connection: sqlite3.Connection, case_id: str, record: dict
) -> int:
    cursor = connection.execute(
        """INSERT INTO recovery_records
           (case_id, action, action_label, amount_recovered, recovered_at,
            reference, recorded_by, actor_id, actor_role, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (
            case_id,
            record["action"],
            record["action_label"],
            record["amount_recovered"],
            record["recovered_at"],
            record["reference"],
            record["recorded_by"],
            record["actor_id"],
            record["actor_role"],
        ),
    )
    return int(cursor.lastrowid)


def recovery_for_case(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM recovery_records WHERE case_id = ? ORDER BY id", (case_id,)
    ).fetchall()
    return [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "action": row["action"],
            "action_label": row["action_label"],
            "amount_recovered": row["amount_recovered"],
            "recovered_at": row["recovered_at"],
            "reference": row["reference"],
            "recorded_by": row["recorded_by"],
            "actor_id": row["actor_id"],
            "actor_role": row["actor_role"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def save_referral(
    connection: sqlite3.Connection, case_id: str, referral: dict
) -> int:
    cursor = connection.execute(
        """INSERT INTO contempt_referrals
           (case_id, grounds, referred_to, referred_at, approved_by,
            evidence_refs_json, actor_id, actor_role, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (
            case_id,
            referral["grounds"],
            referral["referred_to"],
            referral["referred_at"],
            referral["approved_by"],
            json.dumps(referral["evidence_refs"]),
            referral["actor_id"],
            referral["actor_role"],
        ),
    )
    return int(cursor.lastrowid)


def referrals_for_case(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM contempt_referrals WHERE case_id = ? ORDER BY id", (case_id,)
    ).fetchall()
    return [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "grounds": row["grounds"],
            "referred_to": row["referred_to"],
            "referred_at": row["referred_at"],
            "approved_by": row["approved_by"],
            "evidence_refs": json.loads(row["evidence_refs_json"]),
            "actor_id": row["actor_id"],
            "actor_role": row["actor_role"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def has_records(connection: sqlite3.Connection, case_id: str) -> bool:
    """True when any recovery or contempt record exists for the case."""
    for table in ("recovery_records", "contempt_referrals"):
        row = connection.execute(
            f"SELECT 1 FROM {table} WHERE case_id = ? LIMIT 1", (case_id,)
        ).fetchone()
        if row is not None:
            return True
    return False
