"""Case orchestration: load, apply domain transitions, save, and report."""
from __future__ import annotations

import sqlite3

from app.db import all_cases, load_case, save_case, transaction
from app.db import right_of_reply as reply_db
from app.db import charge_sheet as charge_db
from app.db import sanctions as sanctions_db
from app.db import enforcement as enforcement_db
from app.db import appeal as appeal_db
from app.db import investigation as investigation_db
from app.domain.audit import append_audit_event
from app.domain.charge_sheet import ChargeSheetStatus
from app.domain.guards import GuardError, validate_guard
from app.domain.jurisdiction import JURISDICTION_CONFIRMED
from app.domain.right_of_reply import ReplyStatus
from app.domain.state_machine import Case, Role, TransitionError
from app.services.errors import ServiceError


def create_case(connection: sqlite3.Connection, case_id: str) -> dict:
    with transaction(connection):
        if load_case(connection, case_id):
            raise ServiceError(409, "case already exists")
        case = Case(case_id)
        save_case(connection, case)
    return {"id": case.id, "state": case.state.value, "flags": sorted(case.flags)}


def get_case(connection: sqlite3.Connection, case_id: str) -> dict:
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return {
        "id": case.id,
        "state": case.state.value,
        "flags": sorted(case.flags),
        "audit": case.audit,
        "deadlines": {key: value.isoformat() for key, value in case.deadlines.items()},
    }


def list_cases(connection: sqlite3.Connection) -> list[dict]:
    return all_cases(connection)


def add_guard(
    connection: sqlite3.Connection,
    case_id: str,
    guard: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = load_case(connection, case_id)
        if case is None:
            raise ServiceError(404, "case not found")
        if guard == JURISDICTION_CONFIRMED:
            raise ServiceError(
                409,
                "jurisdiction screening must be recorded via POST /cases/{id}/jurisdiction",
            )
        try:
            validate_guard(guard, actor_role)
        except GuardError as exc:
            raise ServiceError(403, str(exc)) from exc
        case.flags.add(guard)
        append_audit_event(
            case,
            action="guard_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            details={"guard": guard},
        )
        save_case(connection, case)
    return {"id": case.id, "flags": sorted(case.flags)}


def apply_transition(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    action: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = load_case(connection, case_id)
        if case is None:
            raise ServiceError(404, "case not found")
        if action == "begin_investigation":
            reply_state = reply_db.load_state(connection, case_id)
            if (reply_state is not None
                    and reply_state["status"] != ReplyStatus.REVIEWED.value):
                raise ServiceError(409, "advocate reply review required before investigation")
        if action == "file_charges":
            if investigation_db.has_no_case(connection, case_id):
                raise ServiceError(
                    409, "a recorded no-case decision blocks filing charges"
                )
            draft = charge_db.load_draft(connection, case_id)
            if draft is None or draft["status"] != ChargeSheetStatus.DRAFT.value:
                raise ServiceError(
                    409, "a charge-sheet draft is required before filing charges"
                )
        if action == "open_appeal_window":
            if not sanctions_db.sanctions_for_case(connection, case_id):
                raise ServiceError(
                    409, "a recorded sanction is required before opening the appeal window"
                )
        if action == "close":
            if not enforcement_db.has_records(connection, case_id):
                raise ServiceError(
                    409, "an enforcement record is required before closing the case"
                )
            if (appeal_db.load_filing(connection, case_id) is not None
                    and appeal_db.load_outcome(connection, case_id) is None):
                raise ServiceError(
                    409, "a recorded appeal outcome is required before closing the case"
                )
        try:
            state = case.apply(action, actor_id, actor_role)
        except TransitionError as exc:
            raise ServiceError(409, str(exc)) from exc
        save_case(connection, case)
    return {"id": case.id, "state": state.value, "audit": case.audit[-1]}
