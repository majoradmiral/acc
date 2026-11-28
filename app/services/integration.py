"""Mock-agency outbox listing and manual sync orchestration."""
from __future__ import annotations

import json
import sqlite3

from app.adapters import (
    ECitizenAdapter,
    JudiciaryCTSAdapter,
    LSKAdvocatesRollAdapter,
    OAGRegistryAdapter,
)
from app.db import load_case, transaction
from app.services.errors import ServiceError


def list_events(connection: sqlite3.Connection, case_id: str | None = None) -> list[dict]:
    if case_id:
        rows = connection.execute(
            "SELECT * FROM integration_outbox WHERE case_id = ? ORDER BY id",
            (case_id,),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM integration_outbox ORDER BY id"
        ).fetchall()
    return [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "adapter": row["adapter"],
            "event_type": row["event_type"],
            "payload": json.loads(row["payload_json"]),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def sync_case(
    connection: sqlite3.Connection,
    case_id: str,
    adapter: str,
    event_type: str,
) -> dict:
    with transaction(connection):
        case = load_case(connection, case_id)
        if case is None:
            raise ServiceError(404, "case not found")
        adapters = {
            "ecitizen": ECitizenAdapter,
            "oag": OAGRegistryAdapter,
            "lsk": LSKAdvocatesRollAdapter,
            "judiciary": JudiciaryCTSAdapter,
        }
        adapter_class = adapters.get(adapter.lower())
        if adapter_class is None:
            raise ServiceError(400, "unknown adapter")
        event_id = adapter_class(connection).emit(
            case_id, event_type,
            {"case_id": case_id, "state": case.state.value},
        )
    return {"outbox_id": event_id}
