"""Enforcement, recovery and contempt-referral orchestration.

Recovery is an ENFORCEMENT action recorded with an audit entry and one mock
outbox event. A contempt referral is a legal decision: it requires the named
``contempt_referral_approved_by_human`` guard and a role check in addition to a
validated referral record. Satisfaction is derived from exact ``Decimal``
amounts, comparing recoveries against recorded sanctions.
"""
from __future__ import annotations

import sqlite3
from decimal import Decimal, InvalidOperation

from app.adapters import JudiciaryCTSAdapter
from app.config import ENFORCEMENT_ACTIONS
from app.db import load_case, save_case, transaction
from app.db import enforcement as enforcement_db
from app.db import sanctions as sanctions_db
from app.domain.audit import append_audit_event
from app.domain.enforcement import (
    CONTEMPT_REFERRAL_APPROVED,
    ContemptReferral,
    EnforcementError,
    RecoveryRecord,
    satisfaction_status,
    validate_referral,
    validate_recovery,
)
from app.domain.state_machine import Role, State
from app.services.errors import ServiceError

RECOVERY_ROLES = frozenset({Role.ENFORCEMENT})
REFERRAL_ROLES = frozenset({Role.ENFORCEMENT, Role.PROSECUTOR})
RECOVERY_STATES = frozenset({State.APPEAL_WINDOW})


def _load_case(connection: sqlite3.Connection, case_id: str):
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return case


def record_recovery(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    action: str,
    amount_recovered: Decimal,
    recovered_at,
    reference: str,
    recorded_by: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        if actor_role not in RECOVERY_ROLES:
            raise ServiceError(
                403, f"role {actor_role.value} cannot record a recovery"
            )
        if case.state not in RECOVERY_STATES:
            raise ServiceError(409, "recovery can only be recorded after the appeal window opens")

        try:
            recovery = RecoveryRecord(
                action=action,
                amount_recovered=Decimal(str(amount_recovered)),
                recovered_at=recovered_at,
                reference=reference,
                recorded_by=recorded_by,
            )
            validate_recovery(recovery, allowed_actions=ENFORCEMENT_ACTIONS)
        except (EnforcementError, InvalidOperation, TypeError, ValueError) as exc:
            raise ServiceError(400, str(exc)) from exc

        record = {
            **recovery.as_dict(),
            "action_label": ENFORCEMENT_ACTIONS[recovery.action],
            "actor_id": actor_id,
            "actor_role": actor_role.value,
        }
        record_id = enforcement_db.save_recovery(connection, case_id, record)
        audit = append_audit_event(
            case,
            action="recovery_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=recovered_at,
            details={
                "action": recovery.action,
                "amount_recovered": recovery.as_dict()["amount_recovered"],
                "reference": recovery.reference,
            },
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "recovery_recorded",
            {"case_id": case_id, "action": recovery.action,
             "amount_recovered": recovery.as_dict()["amount_recovered"]},
        )
    return {
        **record,
        "id": record_id,
        "case_id": case_id,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def record_contempt_referral(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    grounds: str,
    referred_to: str,
    referred_at,
    approved_by: str,
    evidence_refs: list[str],
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        if actor_role not in REFERRAL_ROLES:
            raise ServiceError(
                403, f"role {actor_role.value} cannot make a contempt referral"
            )
        if CONTEMPT_REFERRAL_APPROVED not in case.flags:
            raise ServiceError(
                409, f"missing required flags: {CONTEMPT_REFERRAL_APPROVED}"
            )

        try:
            referral = ContemptReferral(
                grounds=grounds,
                referred_to=referred_to,
                referred_at=referred_at,
                approved_by=approved_by,
                evidence_refs=tuple(evidence_refs),
            )
            validate_referral(referral)
        except (EnforcementError, TypeError, ValueError) as exc:
            raise ServiceError(400, str(exc)) from exc

        record = {
            **referral.as_dict(),
            "actor_id": actor_id,
            "actor_role": actor_role.value,
        }
        record_id = enforcement_db.save_referral(connection, case_id, record)
        audit = append_audit_event(
            case,
            action="contempt_referral_made",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=referred_at,
            details={
                "referred_to": referral.referred_to,
                "approved_by": referral.approved_by,
            },
        )
        save_case(connection, case)
        outbox_id = JudiciaryCTSAdapter(connection).emit(
            case_id,
            "contempt_referral_made",
            {"case_id": case_id, "referred_to": referral.referred_to,
             "approved_by": referral.approved_by},
        )
    return {
        **record,
        "id": record_id,
        "case_id": case_id,
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def get_status(connection: sqlite3.Connection, case_id: str) -> dict:
    _load_case(connection, case_id)
    records = enforcement_db.recovery_for_case(connection, case_id)
    referrals = enforcement_db.referrals_for_case(connection, case_id)
    total_recovered = sum(
        (Decimal(record["amount_recovered"]) for record in records), Decimal("0")
    )
    total_ordered = sum(
        (
            Decimal(sanction["amount"])
            for sanction in sanctions_db.sanctions_for_case(connection, case_id)
            if sanction["amount"] is not None
        ),
        Decimal("0"),
    )
    return {
        "case_id": case_id,
        "records": records,
        "referrals": referrals,
        "total_recovered": str(total_recovered),
        "total_ordered": str(total_ordered),
        "satisfaction": satisfaction_status(total_ordered, total_recovered).value,
    }
