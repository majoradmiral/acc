"""Sanction recording orchestration.

A sanction is a tribunal decision: it requires the TRIBUNAL role, the existing
``ruling_signed`` human guard and a determined case. Each record writes a
hash-chained audit entry and one mock outbox event in the same transaction.
"""
from __future__ import annotations

import sqlite3
from decimal import Decimal, InvalidOperation

from app.adapters import JudiciaryCTSAdapter
from app.config import (
    SANCTION_AMOUNT_LIMIT,
    SANCTION_MAX_SUSPENSION_DAYS,
    SANCTION_TYPES,
)
from app.db import load_case, save_case, transaction
from app.db import sanctions as sanctions_db
from app.domain.audit import append_audit_event
from app.domain.sanction import (
    RULING_SIGNED,
    Sanction,
    SanctionError,
    validate_sanction,
)
from app.domain.state_machine import Role, State
from app.services.errors import ServiceError

RECORDING_ROLES = frozenset({Role.TRIBUNAL})


def _load_case(connection: sqlite3.Connection, case_id: str):
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return case


def record_sanction(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    kind: str,
    summary: str,
    amount: Decimal | None,
    duration_days: int | None,
    imposed_by: str,
    imposed_at,
    ruling_reference: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        if actor_role not in RECORDING_ROLES:
            raise ServiceError(
                403, f"role {actor_role.value} cannot record a sanction"
            )
        if case.state is not State.DETERMINED:
            raise ServiceError(409, "sanctions can only be recorded after determination")
        if RULING_SIGNED not in case.flags:
            raise ServiceError(409, f"missing required flags: {RULING_SIGNED}")

        try:
            sanction = Sanction(
                kind=kind,
                summary=summary,
                amount=None if amount is None else Decimal(str(amount)),
                duration_days=duration_days,
                imposed_by=imposed_by,
                imposed_at=imposed_at,
                ruling_reference=ruling_reference,
            )
            validate_sanction(
                sanction,
                allowed_types=SANCTION_TYPES,
                amount_limit=SANCTION_AMOUNT_LIMIT,
                max_suspension_days=SANCTION_MAX_SUSPENSION_DAYS,
            )
        except (SanctionError, InvalidOperation, TypeError, ValueError) as exc:
            raise ServiceError(400, str(exc)) from exc

        record = {
            **sanction.as_dict(),
            "provision_label": SANCTION_TYPES[sanction.kind],
        }
        sanction_id = sanctions_db.save_sanction(connection, case_id, record)
        audit = append_audit_event(
            case,
            action="sanction_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=imposed_at,
            details={"kind": sanction.kind, "ruling_reference": sanction.ruling_reference},
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "sanction_recorded",
            {"case_id": case_id, "kind": sanction.kind,
             "ruling_reference": sanction.ruling_reference},
        )
    return {
        **record,
        "id": sanction_id,
        "case_id": case_id,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def list_sanctions(connection: sqlite3.Connection, case_id: str) -> dict:
    _load_case(connection, case_id)
    return {
        "case_id": case_id,
        "sanctions": sanctions_db.sanctions_for_case(connection, case_id),
    }
