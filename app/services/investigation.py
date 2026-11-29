"""Investigation findings and no-case decision orchestration.

Both records are human decisions: each requires a named guard and a role check.
Every record writes a hash-chained audit entry and one mock outbox event in the
same transaction. A no-case decision is only available after a no-case finding,
and it blocks later charge filing.
"""
from __future__ import annotations

import sqlite3

from app.adapters import JudiciaryCTSAdapter
from app.config import FINDING_OUTCOMES, NO_CASE_GROUNDS
from app.db import load_case, save_case, transaction
from app.db import investigation as investigation_db
from app.domain.audit import append_audit_event
from app.domain.investigation import (
    INVESTIGATION_FINDINGS_APPROVED,
    NO_CASE_DECISION_APPROVED,
    InvestigationError,
    InvestigationFinding,
    NoCaseDecision,
    validate_finding,
    validate_no_case,
)
from app.domain.state_machine import Role, State
from app.services.errors import ServiceError

FINDINGS_ROLES = frozenset({Role.INVESTIGATOR})
NO_CASE_ROLES = frozenset({Role.INVESTIGATOR, Role.PROSECUTOR})


def _load_case(connection: sqlite3.Connection, case_id: str):
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return case


def _check_role(actor_role: Role, allowed: frozenset[Role], action: str) -> None:
    if actor_role not in allowed:
        raise ServiceError(403, f"role {actor_role.value} cannot {action}")


def _check_state(case) -> None:
    if case.state is not State.UNDER_INVESTIGATION:
        raise ServiceError(409, "investigation records require an active investigation")


def _require_guard(case, guard: str) -> None:
    if guard not in case.flags:
        raise ServiceError(409, f"missing required flags: {guard}")


def get_status(connection: sqlite3.Connection, case_id: str) -> dict:
    _load_case(connection, case_id)
    return {
        "case_id": case_id,
        "findings": investigation_db.load_finding(connection, case_id),
        "no_case": investigation_db.load_no_case(connection, case_id),
    }


def record_findings(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    outcome: str,
    summary: str,
    evidence_refs: list[str],
    prepared_by: str,
    prepared_at,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, FINDINGS_ROLES, "record investigation findings")
        _check_state(case)
        _require_guard(case, INVESTIGATION_FINDINGS_APPROVED)
        if investigation_db.load_finding(connection, case_id) is not None:
            raise ServiceError(409, "investigation findings have already been recorded")

        try:
            finding = InvestigationFinding(
                outcome=outcome,
                summary=summary,
                evidence_refs=tuple(evidence_refs),
                prepared_by=prepared_by,
                prepared_at=prepared_at,
            )
            validate_finding(finding, allowed_outcomes=FINDING_OUTCOMES)
        except (InvestigationError, TypeError, ValueError) as exc:
            raise ServiceError(400, str(exc)) from exc

        record = {
            **finding.as_dict(),
            "outcome_label": FINDING_OUTCOMES[finding.outcome],
            "actor_id": actor_id,
            "actor_role": actor_role.value,
        }
        record_id = investigation_db.save_finding(connection, case_id, record)
        audit = append_audit_event(
            case,
            action="investigation_findings_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=finding.prepared_at,
            details={
                "outcome": finding.outcome,
                "prepared_by": finding.prepared_by,
                "evidence_refs": list(finding.evidence_refs),
            },
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "investigation_findings_recorded",
            {"case_id": case_id, "outcome": finding.outcome,
             "prepared_by": finding.prepared_by},
        )
    return {
        **record,
        "id": record_id,
        "case_id": case_id,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def record_no_case(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    rationale: str,
    grounds: list[str],
    decided_by: str,
    decided_at,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, NO_CASE_ROLES, "record a no-case decision")
        _check_state(case)
        _require_guard(case, NO_CASE_DECISION_APPROVED)
        if investigation_db.load_no_case(connection, case_id) is not None:
            raise ServiceError(409, "a no-case decision has already been recorded")
        if not investigation_db.is_no_case_finding(connection, case_id):
            raise ServiceError(
                409, "a no-case finding is required before a no-case decision"
            )

        try:
            decision = NoCaseDecision(
                rationale=rationale,
                grounds=tuple(grounds),
                decided_by=decided_by,
                decided_at=decided_at,
            )
            validate_no_case(decision, allowed_grounds=NO_CASE_GROUNDS)
        except (InvestigationError, TypeError, ValueError) as exc:
            raise ServiceError(400, str(exc)) from exc

        record = {
            **decision.as_dict(),
            "actor_id": actor_id,
            "actor_role": actor_role.value,
        }
        record_id = investigation_db.save_no_case(connection, case_id, record)
        audit = append_audit_event(
            case,
            action="no_case_decision_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=decision.decided_at,
            details={
                "grounds": list(decision.grounds),
                "decided_by": decision.decided_by,
            },
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "no_case_decision_recorded",
            {"case_id": case_id, "grounds": list(decision.grounds),
             "decided_by": decision.decided_by},
        )
    return {
        **record,
        "id": record_id,
        "case_id": case_id,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }
