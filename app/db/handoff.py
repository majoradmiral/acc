"""Persistence for division handoffs and case assignments."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from app.domain.handoff import Handoff, HandoffStatus
from app.domain.state_machine import Role


def save_handoff(connection: sqlite3.Connection, handoff: Handoff) -> int:
    cursor = connection.execute(
        """INSERT INTO case_handoffs
           (case_id, from_division, to_division, reason, requested_by,
            requested_at, accepted_by, accepted_at, status, rejection_reason,
           rejected_by, rejected_at, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            handoff.case_id,
            handoff.from_division.value,
            handoff.to_division.value,
            handoff.reason,
            handoff.requested_by,
            handoff.requested_at.isoformat(),
            handoff.accepted_by,
            handoff.accepted_at.isoformat() if handoff.accepted_at else None,
            handoff.status.value,
            handoff.rejection_reason,
            handoff.rejected_by,
            handoff.rejected_at.isoformat() if handoff.rejected_at else None,
            handoff.requested_at.isoformat(),
        ),
    )
    return int(cursor.lastrowid)


def update_handoff_status(
    connection: sqlite3.Connection,
    handoff_id: int,
    handoff: Handoff,
    *,
    expected_status: HandoffStatus = HandoffStatus.REQUESTED,
) -> bool:
    cursor = connection.execute(
        """UPDATE case_handoffs
           SET status = ?,
               accepted_by = ?,
               accepted_at = ?,
               rejected_by = ?,
               rejected_at = ?,
               rejection_reason = ?
           WHERE id = ? AND case_id = ? AND status = ?""",
        (
            handoff.status.value,
            handoff.accepted_by,
            handoff.accepted_at.isoformat() if handoff.accepted_at else None,
            handoff.rejected_by,
            handoff.rejected_at.isoformat() if handoff.rejected_at else None,
            handoff.rejection_reason,
            handoff_id,
            handoff.case_id,
            expected_status.value,
        ),
    )
    return cursor.rowcount == 1


def load_handoff(
    connection: sqlite3.Connection, case_id: str, handoff_id: int
) -> Handoff | None:
    row = connection.execute(
        """SELECT id, case_id, from_division, to_division, reason, requested_by,
                  requested_at, accepted_by, accepted_at, status, rejection_reason,
                  rejected_by, rejected_at
           FROM case_handoffs WHERE id = ? AND case_id = ?""",
        (handoff_id, case_id),
    ).fetchone()
    if row is None:
        return None
    return Handoff(
        case_id=row["case_id"],
        from_division=Role(row["from_division"]),
        to_division=Role(row["to_division"]),
        reason=row["reason"],
        requested_by=row["requested_by"],
        requested_at=datetime.fromisoformat(row["requested_at"]),
        accepted_by=row["accepted_by"],
        accepted_at=(
            datetime.fromisoformat(row["accepted_at"])
            if row["accepted_at"] else None
        ),
        status=HandoffStatus(row["status"]),
        rejection_reason=row["rejection_reason"],
        rejected_by=row["rejected_by"],
        rejected_at=(
            datetime.fromisoformat(row["rejected_at"])
            if row["rejected_at"] else None
        ),
    )


def handoffs_for_case(
    connection: sqlite3.Connection, case_id: str
) -> list[dict]:
    rows = connection.execute(
        """SELECT id, case_id, from_division, to_division, reason, requested_by,
                  requested_at, accepted_by, accepted_at, status, rejection_reason,
                  rejected_by, rejected_at, created_at
           FROM case_handoffs WHERE case_id = ? ORDER BY id""",
        (case_id,),
    ).fetchall()
    return [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "from_division": row["from_division"],
            "to_division": row["to_division"],
            "reason": row["reason"],
            "requested_by": row["requested_by"],
            "requested_at": row["requested_at"],
            "accepted_by": row["accepted_by"],
            "accepted_at": row["accepted_at"],
            "status": row["status"],
            "rejection_reason": row["rejection_reason"],
            "rejected_by": row["rejected_by"],
            "rejected_at": row["rejected_at"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def pending_handoffs_for_division(
    connection: sqlite3.Connection, division: str
) -> list[dict]:
    rows = connection.execute(
        """SELECT id, case_id, from_division, to_division, reason, requested_by,
                  requested_at, created_at
           FROM case_handoffs
           WHERE to_division = ? AND status = ?
           ORDER BY requested_at""",
        (division, HandoffStatus.REQUESTED.value),
    ).fetchall()
    return [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "from_division": row["from_division"],
            "to_division": row["to_division"],
            "reason": row["reason"],
            "requested_by": row["requested_by"],
            "requested_at": row["requested_at"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def pending_handoff_case_ids(connection: sqlite3.Connection) -> set[str]:
    rows = connection.execute(
        "SELECT case_id FROM case_handoffs WHERE status = ?",
        (HandoffStatus.REQUESTED.value,),
    ).fetchall()
    return {row["case_id"] for row in rows}


def save_assignment(
    connection: sqlite3.Connection,
    case_id: str,
    division: str,
    officer: str,
) -> None:
    """Insert or replace the division and officer currently holding a case."""
    connection.execute(
        """INSERT INTO case_assignments (case_id, division, officer, updated_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(case_id) DO UPDATE SET
             division = excluded.division,
             officer = excluded.officer,
             updated_at = excluded.updated_at""",
        (case_id, division, officer, datetime.now(timezone.utc).isoformat()),
    )


def load_assignment(
    connection: sqlite3.Connection, case_id: str
) -> dict | None:
    row = connection.execute(
        """SELECT division, officer, updated_at
           FROM case_assignments WHERE case_id = ?""",
        (case_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "division": row["division"],
        "officer": row["officer"],
        "updated_at": row["updated_at"],
    }


def management_case_rows(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        """SELECT cases.id, cases.state, cases.deadlines_json,
                  case_assignments.division, case_assignments.officer,
                  case_assignments.updated_at
           FROM cases
           LEFT JOIN case_assignments ON case_assignments.case_id = cases.id
           ORDER BY cases.id"""
    ).fetchall()
    return [
        {
            "case_id": row["id"],
            "state": row["state"],
            "deadlines_json": row["deadlines_json"],
            "division": row["division"],
            "officer": row["officer"],
            "assigned_at": row["updated_at"],
        }
        for row in rows
    ]
