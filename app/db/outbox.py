"""Persistence operations for reliable integration-outbox delivery."""
from __future__ import annotations

import json
import sqlite3

PENDING = "PENDING"
PROCESSING = "PROCESSING"
DELIVERED = "DELIVERED"
DEAD_LETTER = "DEAD_LETTER"
DELIVERY_STATUSES = (PENDING, PROCESSING, DELIVERED, DEAD_LETTER)


def _event_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "case_id": row["case_id"],
        "adapter": row["adapter"],
        "event_type": row["event_type"],
        "payload": json.loads(row["payload_json"]),
        "emitted": bool(row["emitted"]),
        "created_at": row["created_at"],
        "delivery_status": row["delivery_status"],
        "attempts": row["attempts"],
        "last_error": row["last_error"],
        "delivered_at": row["delivered_at"],
        "next_attempt_at": row["next_attempt_at"],
    }


def event_for_id(connection: sqlite3.Connection, event_id: int) -> dict | None:
    row = connection.execute(
        "SELECT * FROM integration_outbox WHERE id = ?",
        (event_id,),
    ).fetchone()
    return _event_dict(row) if row is not None else None


def list_events(
    connection: sqlite3.Connection,
    case_id: str | None = None,
) -> list[dict]:
    if case_id:
        rows = connection.execute(
            "SELECT * FROM integration_outbox WHERE case_id = ? ORDER BY id",
            (case_id,),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM integration_outbox ORDER BY id"
        ).fetchall()
    return [_event_dict(row) for row in rows]


def claim_next_event(
    connection: sqlite3.Connection,
    *,
    now: str,
    stale_before: str,
    max_attempts: int,
) -> tuple[dict | None, int]:
    """Atomically claim the next eligible event and count expired dead letters."""
    stale_exhausted = connection.execute(
        """UPDATE integration_outbox
           SET delivery_status = ?, last_error = ?,
               processing_started_at = NULL, next_attempt_at = NULL
           WHERE delivery_status = ? AND attempts >= ?
             AND processing_started_at <= ?""",
        (
            DEAD_LETTER,
            "Processing lease expired after maximum delivery attempts",
            PROCESSING,
            max_attempts,
            stale_before,
        ),
    ).rowcount
    pending_exhausted = connection.execute(
        """UPDATE integration_outbox
           SET delivery_status = ?, last_error = ?, next_attempt_at = NULL
           WHERE delivery_status = ? AND attempts >= ?
             AND (next_attempt_at IS NULL OR next_attempt_at <= ?)""",
        (
            DEAD_LETTER,
            "Maximum delivery attempts reached",
            PENDING,
            max_attempts,
            now,
        ),
    ).rowcount
    row = connection.execute(
        """SELECT id
           FROM integration_outbox
           WHERE (
               delivery_status = ?
               AND (next_attempt_at IS NULL OR next_attempt_at <= ?)
               AND attempts < ?
           ) OR (
               delivery_status = ?
               AND processing_started_at <= ?
               AND attempts < ?
           )
           ORDER BY id
           LIMIT 1""",
        (PENDING, now, max_attempts, PROCESSING, stale_before, max_attempts),
    ).fetchone()
    dead_lettered = stale_exhausted + pending_exhausted
    if row is None:
        return None, dead_lettered

    event_id = row["id"]
    connection.execute(
        """UPDATE integration_outbox
           SET delivery_status = ?, attempts = attempts + 1,
               last_error = NULL, next_attempt_at = NULL,
               processing_started_at = ?
           WHERE id = ?""",
        (PROCESSING, now, event_id),
    )
    claimed = connection.execute(
        "SELECT * FROM integration_outbox WHERE id = ?",
        (event_id,),
    ).fetchone()
    claimed_event = _event_dict(claimed)
    claimed_event["_claim_time"] = now
    return claimed_event, dead_lettered


def mark_delivered(
    connection: sqlite3.Connection,
    event_id: int,
    claim_time: str,
    delivered_at: str,
) -> bool:
    cursor = connection.execute(
        """UPDATE integration_outbox
           SET delivery_status = ?, emitted = 1, delivered_at = ?,
               last_error = NULL, next_attempt_at = NULL,
               processing_started_at = NULL
           WHERE id = ? AND delivery_status = ? AND processing_started_at = ?""",
        (DELIVERED, delivered_at, event_id, PROCESSING, claim_time),
    )
    return cursor.rowcount == 1


def mark_failed(
    connection: sqlite3.Connection,
    event_id: int,
    claim_time: str,
    *,
    status: str,
    last_error: str,
    next_attempt_at: str | None,
) -> bool:
    cursor = connection.execute(
        """UPDATE integration_outbox
           SET delivery_status = ?, last_error = ?, next_attempt_at = ?,
               processing_started_at = NULL
           WHERE id = ? AND delivery_status = ? AND processing_started_at = ?""",
        (status, last_error, next_attempt_at, event_id, PROCESSING, claim_time),
    )
    return cursor.rowcount == 1


def retry_dead_letter(
    connection: sqlite3.Connection,
    event_id: int,
    next_attempt_at: str,
) -> bool:
    cursor = connection.execute(
        """UPDATE integration_outbox
           SET delivery_status = ?, attempts = 0, last_error = NULL,
               delivered_at = NULL, next_attempt_at = ?,
               processing_started_at = NULL, emitted = 0
           WHERE id = ? AND delivery_status = ?""",
        (PENDING, next_attempt_at, event_id, DEAD_LETTER),
    )
    return cursor.rowcount == 1


def delivery_stats(connection: sqlite3.Connection) -> dict:
    counts = {status: 0 for status in DELIVERY_STATUSES}
    rows = connection.execute(
        """SELECT delivery_status, COUNT(*) AS count
           FROM integration_outbox GROUP BY delivery_status"""
    ).fetchall()
    for row in rows:
        if row["delivery_status"] in counts:
            counts[row["delivery_status"]] = row["count"]
    adapters = connection.execute(
        """SELECT adapter, delivery_status, COUNT(*) AS count
           FROM integration_outbox
           GROUP BY adapter, delivery_status
           ORDER BY adapter, delivery_status"""
    ).fetchall()
    return {
        "total": sum(counts.values()),
        "pending": counts[PENDING],
        "processing": counts[PROCESSING],
        "delivered": counts[DELIVERED],
        "dead_letter": counts[DEAD_LETTER],
        "by_adapter": [
            {
                "adapter": row["adapter"],
                "delivery_status": row["delivery_status"],
                "count": row["count"],
            }
            for row in adapters
        ],
    }
