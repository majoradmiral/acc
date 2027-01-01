"""Persistence for Registry receipt metadata."""
from __future__ import annotations

import json
import sqlite3

from app.domain.registry import RegistryReceipt


def save_receipt(
    connection: sqlite3.Connection,
    case_id: str,
    receipt: RegistryReceipt,
) -> None:
    data = receipt.as_dict()
    connection.execute(
        """INSERT INTO registry_intakes
           (case_id, channel, received_at, form_language, form_signed,
            filed_on_behalf, authorization_received, documents_received_json,
            file_reference_number, tracking_number, physical_docket_location,
            received_by, recorded_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
        (
            case_id,
            data["channel"],
            data["received_at"],
            data["form_language"],
            int(data["form_signed"]),
            int(data["filed_on_behalf"]),
            (
                None if data["authorization_received"] is None
                else int(data["authorization_received"])
            ),
            json.dumps(data["documents_received"]),
            data["file_reference_number"],
            data["tracking_number"],
            data["physical_docket_location"],
            data["received_by"],
        ),
    )


def receipt_for_case(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM registry_intakes WHERE case_id = ?", (case_id,)
    ).fetchone()
    if row is None:
        return None
    receipt = {
        "case_id": row["case_id"],
        "channel": row["channel"],
        "received_at": row["received_at"],
        "form_language": row["form_language"],
        "form_signed": bool(row["form_signed"]),
        "filed_on_behalf": bool(row["filed_on_behalf"]),
        "authorization_received": (
            None if row["authorization_received"] is None
            else bool(row["authorization_received"])
        ),
        "documents_received": json.loads(row["documents_received_json"]),
        "file_reference_number": row["file_reference_number"],
        "tracking_number": row["tracking_number"],
        "physical_docket_location": row["physical_docket_location"],
        "received_by": row["received_by"],
        "recorded_at": row["recorded_at"],
    }
    gaps = []
    if not receipt["form_signed"]:
        gaps.append("signed_help_form")
    if receipt["filed_on_behalf"] and receipt["authorization_received"] is not True:
        gaps.append("written_authorization")
    receipt["receipt_status"] = "ACTION_REQUIRED" if gaps else "READY_FOR_REVIEW"
    receipt["completion_gaps"] = gaps
    return receipt


def save_help_form(
    connection: sqlite3.Connection,
    case_id: str,
    form: dict,
) -> None:
    connection.execute(
        """INSERT INTO registry_help_forms (case_id, form_json, recorded_at)
           VALUES (?, ?, datetime('now'))
           ON CONFLICT(case_id) DO UPDATE SET
             form_json=excluded.form_json,
             recorded_at=excluded.recorded_at""",
        (case_id, json.dumps(form)),
    )


def help_form_for_case(connection: sqlite3.Connection, case_id: str) -> dict | None:
    row = connection.execute(
        "SELECT form_json FROM registry_help_forms WHERE case_id = ?",
        (case_id,),
    ).fetchone()
    return json.loads(row["form_json"]) if row is not None else None
