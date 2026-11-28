"""Jurisdiction screening orchestration.

The named human guard is set only by this decision record, never by the generic
guard endpoint. Each decision writes a hash-chained audit entry and one mock
adapter outbox event in the same transaction.
"""
from __future__ import annotations

import sqlite3

from app.adapters import ECitizenAdapter, JudiciaryCTSAdapter
from app.config import JURISDICTION_CHECKS, JURISDICTION_LEGAL_BASIS
from app.db import load_case, save_case, transaction
from app.db import jurisdiction as jurisdiction_db
from app.domain.audit import append_audit_event
from app.domain.jurisdiction import (
    JurisdictionDecision,
    JurisdictionError,
    JurisdictionOutcome,
    decision_flags,
    validate_decision,
)
from app.domain.state_machine import Role
from app.services.errors import ServiceError

DECISION_ROLES = frozenset({Role.REGISTRY})


def record_decision(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    outcome: JurisdictionOutcome,
    rationale: str,
    checked_by: str,
    checked_at,
    checks: list[str],
    referral_body: str | None,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = load_case(connection, case_id)
        if case is None:
            raise ServiceError(404, "case not found")
        if actor_role not in DECISION_ROLES:
            raise ServiceError(
                403, f"role {actor_role.value} cannot record a jurisdiction decision"
            )
        if jurisdiction_db.latest_decision(connection, case_id) is not None:
            raise ServiceError(409, "jurisdiction decision has already been recorded")

        try:
            decision = JurisdictionDecision(
                outcome=JurisdictionOutcome(outcome),
                rationale=rationale,
                checked_by=checked_by,
                checked_at=checked_at,
                checks=tuple(checks),
                referral_body=referral_body,
            )
            validate_decision(decision, allowed_checks=JURISDICTION_CHECKS)
        except (ValueError, JurisdictionError) as exc:
            raise ServiceError(400, str(exc)) from exc

        case.flags.update(decision_flags(decision))
        saved = jurisdiction_db.save_decision(
            connection,
            case_id=case_id,
            decision={
                **decision.as_dict(),
                "legal_basis": JURISDICTION_LEGAL_BASIS,  # TO CONFIRM in config
                "actor_id": actor_id,
                "actor_role": actor_role.value,
            },
        )
        audit = append_audit_event(
            case,
            action="jurisdiction_decision_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=checked_at,
            details={
                "outcome": decision.outcome.value,
                "checked_by": decision.checked_by,
                "referral_body": decision.referral_body,
            },
        )
        save_case(connection, case)

        payload = {
            "case_id": case_id,
            "outcome": decision.outcome.value,
            "checked_by": decision.checked_by,
            "checked_at": decision.checked_at.isoformat(),
        }
        if decision.outcome is JurisdictionOutcome.ACCEPTED:
            outbox_id = ECitizenAdapter(connection).emit(
                case_id, "jurisdiction_accepted", payload
            )
        else:
            outbox_id = JudiciaryCTSAdapter(connection).emit(
                case_id,
                "case_referred_out",
                {**payload, "referral_body": decision.referral_body},
            )
    return {
        "case_id": case_id,
        "decision_id": saved,
        "outcome": decision.outcome.value,
        "flags": sorted(case.flags),
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def get_status(connection: sqlite3.Connection, case_id: str) -> dict:
    decisions = jurisdiction_db.decisions_for_case(connection, case_id)
    if not decisions:
        return jurisdiction_db.empty_status(case_id)
    return {
        "case_id": case_id,
        "decision": decisions[-1],
        "decisions": decisions,
    }
