"""Client-funds ledger orchestration and reconciliation."""
from __future__ import annotations

import sqlite3

from app.db import (
    add_ledger_entry,
    ledger_entries,
    load_case,
    transaction,
    verify_ledger_entry,
)
from app.domain.ledger import Entry, reconcile
from app.services.errors import ServiceError


def get_ledger(connection: sqlite3.Connection, case_id: str) -> dict:
    if load_case(connection, case_id) is None:
        raise ServiceError(404, "case not found")
    result = reconcile(ledger_entries(connection, case_id))
    return {
        "received": str(result["received"]),
        "accounted": str(result["accounted"]),
        "unaccounted_gap": str(result["unaccounted_gap"]),
        "complete": result["complete"],
        "needs_human_review": result["needs_human_review"],
        "status": result["status"],
        "pending_review": [
            {"source_evidence_id": entry.source_evidence_id, "amount": str(entry.amount)}
            for entry in result["pending_review"]
        ],
    }


def add_entry(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    tx_date,
    amount,
    direction,
    description: str,
    source_evidence_id: str,
    source_page: int | None = None,
    ocr_confidence: float | None = None,
    human_verified: bool = False,
) -> dict:
    with transaction(connection):
        if load_case(connection, case_id) is None:
            raise ServiceError(404, "case not found")
        entry = Entry(
            tx_date=tx_date,
            amount=amount,
            direction=direction,
            description=description,
            source_evidence_id=source_evidence_id,
            source_page=source_page,
            ocr_confidence=ocr_confidence,
            human_verified=human_verified,
        )
        add_ledger_entry(connection, case_id, entry)
    return {"added": True, "source_evidence_id": entry.source_evidence_id}


def verify_entry(
    connection: sqlite3.Connection,
    entry_id: str,
    case_id: str,
    verified_by: str,
) -> dict:
    with transaction(connection):
        if load_case(connection, case_id) is None:
            raise ServiceError(404, "case not found")
        changed = verify_ledger_entry(connection, case_id, entry_id, True)
        if not changed:
            raise ServiceError(404, "ledger entry not found")
    return {
        "verified": changed,
        "source_evidence_id": entry_id,
        "verified_by": verified_by,
    }
