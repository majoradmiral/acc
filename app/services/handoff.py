"""Division handoff orchestration.

A handoff moves responsibility for a case from one ACC division to another. It
is an administrative transfer, not a merits decision, so it is gated by the
actor's division membership and recorded with the named humans who requested
and accepted it. Each step writes a hash-chained audit entry and a mock-adapter
outbox event in the same transaction.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone

from app.db import (
    load_case,
    save_case,
    transaction,
    enqueue_outbox,
)
from app.db import handoff as handoff_db
from app.domain.audit import append_audit_event
from app.domain.handoff import (
    DIVISIONS,
    DIVISION_ORDER,
    Handoff,
    HandoffError,
    HandoffStatus,
    decide_handoff,
    validate_request,
)
from app.domain.state_machine import Role, State
from app.services.errors import ServiceError

OUTBOX_ADAPTER = "ACC"


def _require_division_role(actor_role: Role) -> None:
    if actor_role not in DIVISIONS:
        raise ServiceError(
            403, f"role {actor_role.value} cannot request or accept a handoff"
        )


def _load_case(connection: sqlite3.Connection, case_id: str):
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return case


def _now() -> datetime:
    return datetime.now(timezone.utc)


def request_handoff(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    to_division: Role,
    reason: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    _require_division_role(actor_role)
    if to_division not in DIVISIONS:
        raise ServiceError(400, "unknown division")
    if not reason.strip():
        raise ServiceError(400, "handoff reason is required")
    if not actor_id.strip():
        raise ServiceError(400, "actor_id is required")

    with transaction(connection):
        case = _load_case(connection, case_id)
        assignment = handoff_db.load_assignment(connection, case_id)
        if assignment is None:
            raise ServiceError(409, "case has no assigned division")
        if assignment["division"] != actor_role.value:
            raise ServiceError(
                403, "only the holding division may request a handoff"
            )
        if assignment["officer"] != actor_id:
            raise ServiceError(
                403, "only the assigned officer may request a handoff"
            )
        from_division = actor_role
        if from_division == to_division:
            raise ServiceError(409, "a handoff must be to a different division")
        pending = handoff_db.handoffs_for_case(connection, case_id)
        if any(item["status"] == HandoffStatus.REQUESTED.value for item in pending):
            raise ServiceError(409, "case already has a pending handoff")
        try:
            handoff = Handoff(
                case_id=case_id,
                from_division=from_division,
                to_division=to_division,
                reason=reason.strip(),
                requested_by=actor_id,
                requested_at=_now(),
            )
            validate_request(handoff)
        except HandoffError as exc:
            raise ServiceError(400, str(exc)) from exc
        try:
            handoff_id = handoff_db.save_handoff(connection, handoff)
        except sqlite3.IntegrityError as exc:
            raise ServiceError(409, "case already has a pending handoff") from exc
        audit = append_audit_event(
            case,
            action="handoff_requested",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=handoff.requested_at,
            details={
                "handoff_id": handoff_id,
                "from_division": from_division.value,
                "to_division": to_division.value,
                "reason_sha256": hashlib.sha256(
                    handoff.reason.encode("utf-8")
                ).hexdigest(),
            },
        )
        save_case(connection, case)
        outbox_id = enqueue_outbox(
            connection,
            case_id,
            OUTBOX_ADAPTER,
            "handoff_requested",
            {
                "case_id": case_id,
                "from_division": from_division.value,
                "to_division": to_division.value,
                "requested_by": actor_id,
            },
        )
    return {
        "id": handoff_id,
        "case_id": case_id,
        "from_division": from_division.value,
        "to_division": to_division.value,
        "status": HandoffStatus.REQUESTED.value,
        "requested_by": actor_id,
        "requested_at": handoff.requested_at.isoformat(),
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def accept_handoff(
    connection: sqlite3.Connection,
    case_id: str,
    handoff_id: int,
    *,
    actor_id: str,
    actor_role: Role,
) -> dict:
    return _decide_handoff(
        connection,
        case_id,
        handoff_id,
        actor_id=actor_id,
        actor_role=actor_role,
        accepted=True,
    )


def reject_handoff(
    connection: sqlite3.Connection,
    case_id: str,
    handoff_id: int,
    *,
    reason: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    return _decide_handoff(
        connection,
        case_id,
        handoff_id,
        actor_id=actor_id,
        actor_role=actor_role,
        accepted=False,
        rejection_reason=reason,
    )


def _decide_handoff(
    connection: sqlite3.Connection,
    case_id: str,
    handoff_id: int,
    *,
    actor_id: str,
    actor_role: Role,
    accepted: bool,
    rejection_reason: str | None = None,
) -> dict:
    _require_division_role(actor_role)
    if not actor_id.strip():
        raise ServiceError(400, "actor_id is required")
    if not accepted and not (rejection_reason or "").strip():
        raise ServiceError(400, "rejection reason is required")

    with transaction(connection):
        case = _load_case(connection, case_id)
        handoff = handoff_db.load_handoff(connection, case_id, handoff_id)
        if handoff is None:
            raise ServiceError(404, "handoff not found")
        if actor_role is not handoff.to_division:
            raise ServiceError(
                403, "only the receiving division may decide this handoff"
            )
        if handoff.status is not HandoffStatus.REQUESTED:
            raise ServiceError(409, "handoff has already been decided")
        try:
            decision = decide_handoff(
                handoff,
                actor_id=actor_id,
                actor_role=actor_role,
                accepted=accepted,
                at=_now(),
                rejection_reason=rejection_reason,
            )
        except HandoffError as exc:
            raise ServiceError(400, str(exc)) from exc
        if not handoff_db.update_handoff_status(connection, handoff_id, decision):
            raise ServiceError(409, "handoff has already been decided")
        if accepted:
            handoff_db.save_assignment(
                connection,
                case_id,
                decision.to_division.value,
                actor_id,
            )
            action = "handoff_accepted"
            event_type = action
        else:
            action = "handoff_rejected"
            event_type = action
        audit_details = {
            "handoff_id": handoff_id,
            "from_division": decision.from_division.value,
            "to_division": decision.to_division.value,
        }
        if decision.rejection_reason is not None:
            audit_details["rejection_reason_sha256"] = hashlib.sha256(
                decision.rejection_reason.encode("utf-8")
            ).hexdigest()
        audit = append_audit_event(
            case,
            action=action,
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=decision.accepted_at or decision.rejected_at,
            details=audit_details,
        )
        save_case(connection, case)
        outbox_id = enqueue_outbox(
            connection,
            case_id,
            OUTBOX_ADAPTER,
            event_type,
            {
                "case_id": case_id,
                "handoff_id": handoff_id,
                "from_division": decision.from_division.value,
                "to_division": decision.to_division.value,
                "decided_by": actor_id,
                "status": decision.status.value,
            },
        )
    result = decision.as_dict()
    result.update(
        {
            "id": handoff_id,
            "audit_seq": audit["seq"],
            "outbox_id": outbox_id,
        }
    )
    return result


def get_case_handoffs(
    connection: sqlite3.Connection,
    case_id: str,
    actor_role: Role,
) -> list[dict]:
    _load_case(connection, case_id)
    if actor_role is Role.SUPERADMIN:
        return handoff_db.handoffs_for_case(connection, case_id)
    assignment = handoff_db.load_assignment(connection, case_id)
    handoffs = handoff_db.handoffs_for_case(connection, case_id)
    permitted_roles = {
        handoff["from_division"] for handoff in handoffs
    } | {
        handoff["to_division"] for handoff in handoffs
    }
    if assignment is not None:
        permitted_roles.add(assignment["division"])
    if actor_role.value not in permitted_roles:
        raise ServiceError(403, "role cannot view this case's handoffs")
    return handoffs


def _case_queue_item(
    row: dict,
    now: datetime,
    *,
    can_request_handoff: bool = False,
) -> dict:
    deadlines = json.loads(row["deadlines_json"])
    closed_states = {
        State.CLOSED.value,
        State.CLOSED_SETTLED.value,
        State.REDIRECTED.value,
    }
    active_deadline_states = {
        "advocate_response": {State.NOTICE_ISSUED.value},
        "appeal_deadline": {State.APPEAL_WINDOW.value},
    }
    overdue_deadlines = []
    if row["state"] not in closed_states:
        for name, value in deadlines.items():
            if (
                name in active_deadline_states
                and row["state"] not in active_deadline_states[name]
            ):
                continue
            due_at = datetime.fromisoformat(value)
            if due_at.tzinfo is None:
                due_at = due_at.replace(tzinfo=timezone.utc)
            if due_at <= now:
                overdue_deadlines.append(name)
    return {
        "case_id": row["case_id"],
        "state": row["state"],
        "officer": row["officer"],
        "assigned_at": row["assigned_at"],
        "overdue": bool(overdue_deadlines),
        "overdue_deadlines": sorted(overdue_deadlines),
        "can_request_handoff": can_request_handoff,
    }


def management_queues(
    connection: sqlite3.Connection,
    actor_role: Role,
    actor_id: str,
) -> dict:
    if actor_role is Role.SUPERADMIN:
        visible_divisions = list(DIVISION_ORDER)
    elif actor_role in DIVISIONS:
        visible_divisions = [actor_role]
    else:
        raise ServiceError(403, "role cannot view management queues")

    cases = handoff_db.management_case_rows(connection)
    pending_case_ids = handoff_db.pending_handoff_case_ids(connection)
    now = _now()
    queues = []
    for division in visible_divisions:
        queue_cases = [
            _case_queue_item(
                row,
                now,
                can_request_handoff=(
                    division is actor_role
                    and row["officer"] == actor_id
                    and row["case_id"] not in pending_case_ids
                ),
            )
            for row in cases
            if row["division"] == division.value
        ]
        pending = [
            {
                **item,
                "can_decide": division is actor_role,
            }
            for item in (
                handoff_db.pending_handoffs_for_division(
                    connection, division.value
                )
                if actor_role is Role.SUPERADMIN or division is actor_role
                else []
            )
        ]
        queues.append(
            {
                "division": division.value,
                "cases": queue_cases,
                "case_count": len(queue_cases),
                "overdue_count": sum(item["overdue"] for item in queue_cases),
                "pending_handoffs": pending,
                "pending_handoff_count": len(pending),
            }
        )

    unassigned = []
    if actor_role is Role.SUPERADMIN:
        unassigned = [
            _case_queue_item(row, now) for row in cases if row["division"] is None
        ]
    return {"queues": queues, "unassigned": unassigned}
