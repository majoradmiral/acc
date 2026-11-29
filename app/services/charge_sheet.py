"""Charge-sheet draft and filing orchestration.

Preparing a draft is recorded in the hash-chained audit log and emits one mock
outbox event. Filing is a legal decision: it requires the existing named human
guards, a PROSECUTOR role and an approved draft, and applies the unchanged
state-machine transition in the same transaction.
"""
from __future__ import annotations

import sqlite3

from app.adapters import JudiciaryCTSAdapter
from app.config import CHARGE_PROVISIONS
from app.db import load_case, save_case, transaction
from app.db import charge_sheet as charge_db
from app.db import investigation as investigation_db
from app.domain.audit import append_audit_event
from app.domain.charge_sheet import (
    ChargeCount,
    ChargeSheetDraft,
    ChargeSheetError,
    ChargeSheetStatus,
    validate_draft,
)
from app.domain.state_machine import (
    TRANSITIONS,
    Role,
    State,
    TransitionError,
)
from app.services.errors import ServiceError

DRAFT_ROLES = frozenset({Role.INVESTIGATOR, Role.PROSECUTOR})
FILING_ROLES = frozenset({Role.PROSECUTOR})
FILING_GUARDS = TRANSITIONS[State.UNDER_INVESTIGATION]["file_charges"].requires


def _load_case(connection: sqlite3.Connection, case_id: str):
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return case


def _check_role(actor_role: Role, allowed: frozenset[Role], action: str) -> None:
    if actor_role not in allowed:
        raise ServiceError(403, f"role {actor_role.value} cannot {action}")


def get_draft(connection: sqlite3.Connection, case_id: str) -> dict:
    draft = charge_db.load_draft(connection, case_id)
    return {"case_id": case_id, "draft": draft}


def create_draft(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    counts: list[dict],
    prepared_by: str,
    prepared_at,
    notes: str | None,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, DRAFT_ROLES, "prepare a charge-sheet draft")
        if case.state is not State.UNDER_INVESTIGATION:
            raise ServiceError(409, "charges can only be drafted during investigation")
        existing = charge_db.load_draft(connection, case_id)
        if existing is not None and existing["status"] == ChargeSheetStatus.FILED.value:
            raise ServiceError(409, "charges have already been filed")

        try:
            draft = ChargeSheetDraft(
                counts=tuple(
                    ChargeCount(
                        provision=count["provision"],
                        particulars=count["particulars"],
                        evidence_refs=tuple(count.get("evidence_refs", ())),
                    )
                    for count in counts
                ),
                prepared_by=prepared_by,
                prepared_at=prepared_at,
                notes=notes,
            )
            validate_draft(draft, allowed_provisions=CHARGE_PROVISIONS)
        except (KeyError, TypeError, ChargeSheetError) as exc:
            raise ServiceError(400, str(exc)) from exc

        stored = {
            "status": ChargeSheetStatus.DRAFT.value,
            "counts": [
                {**count.as_dict(),
                 "provision_label": CHARGE_PROVISIONS[count.provision]}
                for count in draft.counts
            ],
            "prepared_by": draft.prepared_by,
            "prepared_at": draft.prepared_at.isoformat(),
            "notes": draft.notes,
        }
        charge_db.save_draft(connection, case_id, stored)
        audit = append_audit_event(
            case,
            action="charge_sheet_drafted",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=prepared_at,
            details={"counts": len(draft.counts), "prepared_by": draft.prepared_by},
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "charge_sheet_drafted",
            {"case_id": case_id, "counts": len(draft.counts),
             "prepared_by": draft.prepared_by},
        )
    return {**stored, "case_id": case_id, "audit_seq": audit["seq"],
            "outbox_id": outbox_id}


def file_charges(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, FILING_ROLES, "file charges")
        if investigation_db.has_no_case(connection, case_id):
            raise ServiceError(409, "a recorded no-case decision blocks filing charges")
        draft = charge_db.load_draft(connection, case_id)
        if draft is None:
            raise ServiceError(409, "a charge-sheet draft is required before filing charges")
        if draft["status"] == ChargeSheetStatus.FILED.value:
            raise ServiceError(409, "charges have already been filed")
        missing = [guard for guard in FILING_GUARDS if guard not in case.flags]
        if missing:
            raise ServiceError(409, "missing required flags: " + ", ".join(missing))
        try:
            state = case.apply("file_charges", actor_id, actor_role)
        except TransitionError as exc:
            raise ServiceError(409, str(exc)) from exc

        charge_db.save_draft(
            connection,
            case_id,
            {**draft, "status": ChargeSheetStatus.FILED.value},
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "charges_filed",
            {"case_id": case_id, "counts": len(draft["counts"]),
             "filed_by": actor_id},
        )
    return {
        "case_id": case_id,
        "state": state.value,
        "audit_seq": case.audit[-1]["seq"],
        "outbox_id": outbox_id,
    }
