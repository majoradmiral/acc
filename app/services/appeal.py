"""Appeal filing, stay and outcome orchestration.

Filing is checked against the authoritative appeal deadline on the case. A stay
and an outcome are legal decisions: each requires a named human guard and a
TRIBUNAL role check. Every record writes a hash-chained audit entry and one mock
outbox event in the same transaction.
"""
from __future__ import annotations

import sqlite3

from app.adapters import JudiciaryCTSAdapter
from app.config import APPEAL_ACTOR_KINDS, APPEAL_OUTCOMES, APPEAL_PERIOD_DAYS
from app.db import load_case, save_case, transaction
from app.db import appeal as appeal_db
from app.domain.audit import append_audit_event
from app.domain.appeal import (
    APPEAL_OUTCOME_RECORDED,
    APPEAL_STAY_APPROVED,
    AppealError,
    AppealFiling,
    AppealOutcome,
    StayOfExecution,
    is_timely,
    validate_filing,
    validate_outcome,
    validate_stay,
)
from app.domain.state_machine import Role, State
from app.services.errors import ServiceError

FILING_ROLES = frozenset({Role.REGISTRY, Role.ENFORCEMENT})
DECISION_ROLES = frozenset({Role.TRIBUNAL})


def _load_case(connection: sqlite3.Connection, case_id: str):
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return case


def _check_role(actor_role: Role, allowed: frozenset[Role], action: str) -> None:
    if actor_role not in allowed:
        raise ServiceError(403, f"role {actor_role.value} cannot {action}")


def _require_guard(case, guard: str) -> None:
    if guard not in case.flags:
        raise ServiceError(409, f"missing required flags: {guard}")


def record_filing(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    filed_by: str,
    filed_by_kind: str,
    filed_at,
    grounds: str,
    case_number: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, FILING_ROLES, "record an appeal filing")
        if case.state is not State.APPEAL_WINDOW:
            raise ServiceError(409, "appeals can only be filed during the appeal window")
        if appeal_db.load_filing(connection, case_id) is not None:
            raise ServiceError(409, "an appeal has already been filed for this case")

        deadline = case.deadlines.get("appeal_deadline")
        if deadline is None:
            raise ServiceError(409, "the appeal window has no recorded deadline")

        try:
            filing = AppealFiling(
                filed_by=filed_by,
                filed_by_kind=filed_by_kind,
                filed_at=filed_at,
                grounds=grounds,
                case_number=case_number,
            )
            validate_filing(filing, allowed_kinds=APPEAL_ACTOR_KINDS)
        except AppealError as exc:
            raise ServiceError(400, str(exc)) from exc

        if not is_timely(filing.filed_at, deadline):
            raise ServiceError(
                409,
                f"appeal was filed after the {APPEAL_PERIOD_DAYS}-day deadline "
                f"({deadline.isoformat()})",
            )

        record = {
            **filing.as_dict(),
            "actor_id": actor_id,
            "actor_role": actor_role.value,
        }
        record_id = appeal_db.save_filing(connection, case_id, record)
        audit = _audit_event(
            case, "appeal_filed", actor_id, actor_role, filing.filed_at,
            {
                "case_number": filing.case_number,
                "filed_by_kind": filing.filed_by_kind,
                "timely": True,
            },
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "appeal_filed",
            {"case_id": case_id, "case_number": filing.case_number,
             "filed_at": filing.filed_at.isoformat()},
        )
    return {
        **record,
        "id": record_id,
        "case_id": case_id,
        "timely": True,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def record_stay(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    approved_by: str,
    approved_at,
    conditions: str,
    order_reference: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, DECISION_ROLES, "record an appeal stay")
        _require_guard(case, APPEAL_STAY_APPROVED)

        try:
            stay = StayOfExecution(
                approved_by=approved_by,
                approved_at=approved_at,
                conditions=conditions,
                order_reference=order_reference,
            )
            validate_stay(stay)
        except AppealError as exc:
            raise ServiceError(400, str(exc)) from exc

        record = {
            **stay.as_dict(),
            "actor_id": actor_id,
            "actor_role": actor_role.value,
        }
        record_id = appeal_db.save_stay(connection, case_id, record)
        audit = _audit_event(
            case, "appeal_stay_recorded", actor_id, actor_role, approved_at,
            {"order_reference": stay.order_reference, "approved_by": stay.approved_by},
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "appeal_stay_recorded",
            {"case_id": case_id, "order_reference": stay.order_reference},
        )
    return {
        **record,
        "id": record_id,
        "case_id": case_id,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def record_outcome(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    outcome: str,
    decided_by: str,
    decided_at,
    ruling_reference: str,
    summary: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, DECISION_ROLES, "record an appeal outcome")
        _require_guard(case, APPEAL_OUTCOME_RECORDED)

        try:
            decision = AppealOutcome(
                outcome=outcome,
                decided_by=decided_by,
                decided_at=decided_at,
                ruling_reference=ruling_reference,
                summary=summary,
            )
            validate_outcome(decision, allowed_outcomes=APPEAL_OUTCOMES)
        except AppealError as exc:
            raise ServiceError(400, str(exc)) from exc

        record = {
            **decision.as_dict(),
            "outcome_label": APPEAL_OUTCOMES[decision.outcome],
            "actor_id": actor_id,
            "actor_role": actor_role.value,
        }
        record_id = appeal_db.save_outcome(connection, case_id, record)
        audit = _audit_event(
            case, "appeal_outcome_recorded", actor_id, actor_role, decided_at,
            {"outcome": decision.outcome,
             "ruling_reference": decision.ruling_reference},
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "appeal_outcome_recorded",
            {"case_id": case_id, "outcome": decision.outcome,
             "ruling_reference": decision.ruling_reference},
        )
    return {
        **record,
        "id": record_id,
        "case_id": case_id,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def _audit_event(case, action, actor_id, actor_role, at, details):
    return append_audit_event(
        case,
        action=action,
        actor_id=actor_id,
        actor_role=actor_role.value,
        at=at,
        details=details,
    )


def get_status(connection: sqlite3.Connection, case_id: str) -> dict:
    _load_case(connection, case_id)
    return {
        "case_id": case_id,
        "filing": appeal_db.load_filing(connection, case_id),
        "stay": appeal_db.load_stay(connection, case_id),
        "outcome": appeal_db.load_outcome(connection, case_id),
        "appeal_period_days": APPEAL_PERIOD_DAYS,
    }
