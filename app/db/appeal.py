"""Persistence for appeal filing, stay and outcome records (Plane A artifacts)."""
from __future__ import annotations

import sqlite3


def _insert(
    connection: sqlite3.Connection, table: str, case_id: str, record: dict,
    columns: tuple[str, ...],
) -> int:
    placeholders = ", ".join("?" for _ in columns)
    cursor = connection.execute(
        f"""INSERT INTO {table}
           (case_id, {', '.join(columns)}, created_at)
           VALUES (?, {placeholders}, datetime('now'))""",
        (case_id, *(record[column] for column in columns)),
    )
    return int(cursor.lastrowid)


def _load(connection: sqlite3.Connection, table: str, case_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT * FROM {table} WHERE case_id = ?", (case_id,)
    ).fetchone()
    if row is None:
        return None
    return {key: row[key] for key in row.keys() if key != "case_id"}


def save_filing(connection: sqlite3.Connection, case_id: str, record: dict) -> int:
    return _insert(
        connection, "appeal_filings", case_id, record,
        ("filed_by", "filed_by_kind", "filed_at", "grounds", "case_number",
         "actor_id", "actor_role"),
    )


def load_filing(connection: sqlite3.Connection, case_id: str) -> dict | None:
    return _load(connection, "appeal_filings", case_id)


def save_stay(connection: sqlite3.Connection, case_id: str, record: dict) -> int:
    return _insert(
        connection, "appeal_stays", case_id, record,
        ("approved_by", "approved_at", "conditions", "order_reference",
         "actor_id", "actor_role"),
    )


def load_stay(connection: sqlite3.Connection, case_id: str) -> dict | None:
    return _load(connection, "appeal_stays", case_id)


def save_outcome(connection: sqlite3.Connection, case_id: str, record: dict) -> int:
    return _insert(
        connection, "appeal_outcomes", case_id, record,
        ("outcome", "outcome_label", "decided_by", "decided_at",
         "ruling_reference", "summary", "actor_id", "actor_role"),
    )


def load_outcome(connection: sqlite3.Connection, case_id: str) -> dict | None:
    return _load(connection, "appeal_outcomes", case_id)
