"""Right-of-reply orchestration: service, reply, extension and review.

Every change loads the case, checks the named human guard and role, calls pure
domain rules, persists the event, appends a hash-chained audit entry and emits
one mock-adapter outbox event in the same transaction.
"""
from __future__ import annotations

from datetime import datetime
import sqlite3

from app.adapters import ECitizenAdapter, LSKAdvocatesRollAdapter, OAGRegistryAdapter
from app.config import ADVOCATE_ACTOR_KIND, NOTICE_RESPONSE_DAYS
from app.db import load_case, save_case, transaction
from app.db import right_of_reply as reply_db
from app.domain.audit import append_audit_event
from app.domain.right_of_reply import (
    ADVOCATE_REPLY_REVIEWED,
    NOTICE_SERVICE_CONFIRMED,
    REPLY_EXTENSION_APPROVED,
    AdvocateReply,
    Actor,
    NoticeService,
    ReplyExtension,
    ReplyReview,
    ReplyStatus,
    RightOfReplyError,
    response_due_date,
    validate_extension,
    validate_notice_service,
    validate_reply,
    validate_review,
)
from app.domain.state_machine import Role
from app.services.errors import ServiceError

SERVICE_ROLES = frozenset({Role.REGISTRY, Role.INVESTIGATOR})
RECORDING_ROLES = frozenset({Role.REGISTRY, Role.INVESTIGATOR})
EXTENSION_ROLES = frozenset({Role.INVESTIGATOR})
REVIEW_ROLES = frozenset({Role.INVESTIGATOR, Role.PROSECUTOR})


def _load_case(connection: sqlite3.Connection, case_id: str):
    case = load_case(connection, case_id)
    if case is None:
        raise ServiceError(404, "case not found")
    return case


def _check_role(actor_role: Role, allowed: frozenset[Role], action: str) -> None:
    if actor_role not in allowed:
        raise ServiceError(403, f"role {actor_role.value} cannot {action}")


def _check_guard(case, guard: str) -> None:
    if guard not in case.flags:
        raise ServiceError(409, f"missing required flags: {guard}")


def _state_or_error(connection: sqlite3.Connection, case_id: str) -> dict:
    state = reply_db.load_state(connection, case_id)
    if state is None:
        raise ServiceError(409, "notice service has not been recorded")
    return state


def get_status(connection: sqlite3.Connection, case_id: str) -> dict:
    state = reply_db.load_state(connection, case_id)
    if state is None:
        return reply_db.empty_status(case_id)
    return {**state, "events": reply_db.events_for_case(connection, case_id)}


def record_service(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    served_at: datetime,
    served_by: str,
    method: str,
    proof_reference: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, SERVICE_ROLES, "record notice service")
        _check_guard(case, NOTICE_SERVICE_CONFIRMED)
        try:
            service = NoticeService(
                served_at=served_at,
                served_by=served_by,
                method=method,
                proof_reference=proof_reference,
            )
            validate_notice_service(service)
            due_at = response_due_date(served_at, NOTICE_RESPONSE_DAYS)
        except RightOfReplyError as exc:
            raise ServiceError(400, str(exc)) from exc

        state = {
            "case_id": case_id,
            "served_at": served_at.isoformat(),
            "due_at": due_at.isoformat(),
            "status": ReplyStatus.AWAITING_REPLY.value,
            "extension_count": 0,
            "reply": None,
            "reviewed_at": None,
        }
        reply_db.save_state(connection, case_id, state)
        audit = append_audit_event(
            case,
            action="notice_service_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=served_at,
            details={"proof_reference": proof_reference, "due_at": due_at.isoformat()},
        )
        save_case(connection, case)
        reply_db.save_event(
            connection,
            case_id=case_id,
            event_type="notice_service_recorded",
            actor_kind=actor_role.value,
            actor_id=actor_id,
            occurred_at=served_at.isoformat(),
            due_at=due_at.isoformat(),
            payload={"method": method, "proof_reference": proof_reference},
        )
        outbox_id = ECitizenAdapter(connection).emit(
            case_id,
            "notice_served",
            {"case_id": case_id, "served_at": served_at.isoformat(),
             "due_at": due_at.isoformat()},
        )
    return {
        "case_id": case_id,
        "status": state["status"],
        "served_at": state["served_at"],
        "due_at": state["due_at"],
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def record_reply(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    advocate_id: str,
    advocate_name: str,
    received_at: datetime,
    summary: str,
    document_reference: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, RECORDING_ROLES, "record an advocate reply")
        state = _state_or_error(connection, case_id)
        if state["status"] == ReplyStatus.REVIEWED.value:
            raise ServiceError(409, "reply has already been reviewed")
        try:
            reply = AdvocateReply(
                advocate_id=advocate_id,
                advocate_name=advocate_name,
                received_at=received_at,
                summary=summary,
                document_reference=document_reference,
                actor=Actor(kind=ADVOCATE_ACTOR_KIND, id=advocate_id),
            )
            validate_reply(reply)
        except RightOfReplyError as exc:
            raise ServiceError(400, str(exc)) from exc

        state["reply"] = reply.as_dict()
        state["status"] = ReplyStatus.REPLY_RECEIVED.value
        reply_db.save_state(connection, case_id, state)
        audit = append_audit_event(
            case,
            action="advocate_reply_recorded",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=received_at,
            details={"advocate_id": advocate_id,
                     "document_reference": document_reference},
        )
        save_case(connection, case)
        reply_db.save_event(
            connection,
            case_id=case_id,
            event_type="advocate_reply_recorded",
            actor_kind=ADVOCATE_ACTOR_KIND,
            actor_id=advocate_id,
            occurred_at=received_at.isoformat(),
            due_at=state["due_at"],
            payload={"document_reference": document_reference},
        )
        outbox_id = LSKAdvocatesRollAdapter(connection).emit(
            case_id,
            "advocate_reply_recorded",
            {"case_id": case_id, "advocate_id": advocate_id,
             "received_at": received_at.isoformat()},
        )
    return {
        "case_id": case_id,
        "status": state["status"],
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def grant_extension(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    extended_to: datetime,
    reason: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, EXTENSION_ROLES, "grant a reply extension")
        _check_guard(case, REPLY_EXTENSION_APPROVED)
        state = _state_or_error(connection, case_id)
        if state["due_at"] is None:
            raise ServiceError(409, "no response deadline is recorded")
        current_due = datetime.fromisoformat(state["due_at"])
        try:
            validate_extension(ReplyExtension(extended_to=extended_to, reason=reason),
                               current_due)
        except RightOfReplyError as exc:
            raise ServiceError(400, str(exc)) from exc

        state["due_at"] = extended_to.isoformat()
        state["status"] = ReplyStatus.EXTENDED.value
        state["extension_count"] += 1
        reply_db.save_state(connection, case_id, state)
        audit = append_audit_event(
            case,
            action="reply_extension_granted",
            actor_id=actor_id,
            actor_role=actor_role.value,
            details={"extended_to": state["due_at"], "reason": reason},
        )
        save_case(connection, case)
        reply_db.save_event(
            connection,
            case_id=case_id,
            event_type="reply_extension_granted",
            actor_kind=actor_role.value,
            actor_id=actor_id,
            occurred_at=datetime.now().isoformat(),
            due_at=state["due_at"],
            payload={"reason": reason},
        )
        outbox_id = ECitizenAdapter(connection).emit(
            case_id,
            "reply_extension_granted",
            {"case_id": case_id, "extended_to": state["due_at"]},
        )
    return {
        "case_id": case_id,
        "status": state["status"],
        "due_at": state["due_at"],
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def review_reply(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    reviewed_at: datetime,
    reviewed_by: str,
    notes: str,
    actor_id: str,
    actor_role: Role,
) -> dict:
    with transaction(connection):
        case = _load_case(connection, case_id)
        _check_role(actor_role, REVIEW_ROLES, "review an advocate reply")
        _check_guard(case, ADVOCATE_REPLY_REVIEWED)
        state = _state_or_error(connection, case_id)
        if state["reply"] is None:
            raise ServiceError(409, "no advocate reply is recorded")
        try:
            validate_review(ReplyReview(
                reviewed_at=reviewed_at, reviewed_by=reviewed_by, notes=notes,
            ))
        except RightOfReplyError as exc:
            raise ServiceError(400, str(exc)) from exc

        state["reviewed_at"] = reviewed_at.isoformat()
        state["status"] = ReplyStatus.REVIEWED.value
        reply_db.save_state(connection, case_id, state)
        audit = append_audit_event(
            case,
            action="advocate_reply_reviewed",
            actor_id=actor_id,
            actor_role=actor_role.value,
            at=reviewed_at,
            details={"reviewed_by": reviewed_by},
        )
        save_case(connection, case)
        reply_db.save_event(
            connection,
            case_id=case_id,
            event_type="advocate_reply_reviewed",
            actor_kind=actor_role.value,
            actor_id=actor_id,
            occurred_at=reviewed_at.isoformat(),
            due_at=state["due_at"],
            payload={"reviewed_by": reviewed_by},
        )
        outbox_id = OAGRegistryAdapter(connection).emit(
            case_id,
            "advocate_reply_reviewed",
            {"case_id": case_id, "reviewed_at": reviewed_at.isoformat()},
        )
    return {
        "case_id": case_id,
        "status": state["status"],
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }
