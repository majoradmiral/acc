"""Mock-agency outbox delivery and manual sync orchestration."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import sqlite3

from app.adapters import (
    BaseAdapter,
    ECitizenAdapter,
    JudiciaryCTSAdapter,
    LSKAdvocatesRollAdapter,
    OAGRegistryAdapter,
)
from app.config import (
    OUTBOX_DEFAULT_BATCH_SIZE,
    OUTBOX_MAX_BATCH_SIZE,
    OUTBOX_MAX_ATTEMPTS,
    OUTBOX_PROCESSING_LEASE_SECONDS,
    OUTBOX_RETRY_BASE_SECONDS,
    OUTBOX_RETRY_MAX_SECONDS,
)
from app.db import enqueue_outbox, load_case, save_case, transaction
from app.db import outbox as outbox_db
from app.domain.audit import append_audit_event
from app.domain.state_machine import Role
from app.services.errors import ServiceError

ADAPTERS: dict[str, type[BaseAdapter]] = {
    "ACC": BaseAdapter,
    "ECitizenAdapter": ECitizenAdapter,
    "OAGRegistryAdapter": OAGRegistryAdapter,
    "LSKAdvocatesRollAdapter": LSKAdvocatesRollAdapter,
    "JudiciaryCTSAdapter": JudiciaryCTSAdapter,
}
SYNC_ADAPTERS: dict[str, type[BaseAdapter]] = {
    "ecitizen": ECitizenAdapter,
    "oag": OAGRegistryAdapter,
    "lsk": LSKAdvocatesRollAdapter,
    "judiciary": JudiciaryCTSAdapter,
}


def _require_superadmin(actor_role: Role) -> None:
    if actor_role is not Role.SUPERADMIN:
        raise ServiceError(403, "role cannot operate the integration outbox")


def list_events(connection: sqlite3.Connection, case_id: str | None = None) -> list[dict]:
    return outbox_db.list_events(connection, case_id)


def outbox_stats(connection: sqlite3.Connection, actor_role: Role) -> dict:
    _require_superadmin(actor_role)
    return outbox_db.delivery_stats(connection)


def process_outbox(
    connection: sqlite3.Connection,
    actor_role: Role,
    limit: int | None = None,
) -> dict:
    _require_superadmin(actor_role)
    batch_size = OUTBOX_DEFAULT_BATCH_SIZE if limit is None else limit
    if batch_size < 1 or batch_size > OUTBOX_MAX_BATCH_SIZE:
        raise ServiceError(
            422,
            f"limit must be between 1 and {OUTBOX_MAX_BATCH_SIZE}",
        )

    processed = 0
    delivered = 0
    retry_scheduled = 0
    dead_lettered = 0
    results: list[dict] = []

    while processed < batch_size:
        now = datetime.now(timezone.utc)
        now_text = now.isoformat()
        stale_before = (
            now - timedelta(seconds=OUTBOX_PROCESSING_LEASE_SECONDS)
        ).isoformat()
        with transaction(connection):
            event, newly_dead_lettered = outbox_db.claim_next_event(
                connection,
                now=now_text,
                stale_before=stale_before,
                max_attempts=OUTBOX_MAX_ATTEMPTS,
            )
        dead_lettered += newly_dead_lettered
        if event is None:
            break

        processed += 1
        claim_time = event.pop("_claim_time")
        adapter_class = ADAPTERS.get(event["adapter"])
        try:
            if adapter_class is None:
                raise RuntimeError("unregistered local adapter")
            adapter_class(connection).deliver(
                event_id=event["id"],
                event_type=event["event_type"],
                payload=event["payload"],
            )
        except Exception:
            is_dead_letter = event["attempts"] >= OUTBOX_MAX_ATTEMPTS
            status = (
                outbox_db.DEAD_LETTER if is_dead_letter else outbox_db.PENDING
            )
            if is_dead_letter:
                next_attempt_at = None
                safe_error = "Maximum delivery attempts reached"
            else:
                delay = min(
                    OUTBOX_RETRY_BASE_SECONDS * 2 ** (event["attempts"] - 1),
                    OUTBOX_RETRY_MAX_SECONDS,
                )
                next_attempt_at = (
                    datetime.now(timezone.utc) + timedelta(seconds=delay)
                ).isoformat()
                safe_error = "Adapter delivery failed"
            with transaction(connection):
                updated = outbox_db.mark_failed(
                    connection,
                    event["id"],
                    claim_time,
                    status=status,
                    last_error=safe_error,
                    next_attempt_at=next_attempt_at,
                )
            if not updated:
                results.append({"id": event["id"], "status": "STALE_CLAIM"})
                continue
            if is_dead_letter:
                dead_lettered += 1
            else:
                retry_scheduled += 1
            results.append({"id": event["id"], "status": status})
            continue

        with transaction(connection):
            updated = outbox_db.mark_delivered(
                connection,
                event["id"],
                claim_time,
                datetime.now(timezone.utc).isoformat(),
            )
        if not updated:
            results.append({"id": event["id"], "status": "STALE_CLAIM"})
            continue
        delivered += 1
        results.append({"id": event["id"], "status": outbox_db.DELIVERED})

    return {
        "processed": processed,
        "delivered": delivered,
        "retry_scheduled": retry_scheduled,
        "dead_lettered": dead_lettered,
        "results": results,
    }


def retry_event(
    connection: sqlite3.Connection,
    event_id: int,
    actor_id: str,
    actor_role: Role,
) -> dict:
    _require_superadmin(actor_role)
    with transaction(connection):
        event = outbox_db.event_for_id(connection, event_id)
        if event is None:
            raise ServiceError(404, "outbox event not found")
        if event["delivery_status"] != outbox_db.DEAD_LETTER:
            raise ServiceError(409, "only dead-letter events can be retried")

        case = load_case(connection, event["case_id"])
        if case is None:
            raise ServiceError(404, "case not found")
        previous_error = event["last_error"]
        audit_entry = append_audit_event(
            case,
            action="outbox_retry_requested",
            actor_id=actor_id,
            actor_role=actor_role.value,
            details={
                "outbox_id": event_id,
                "previous_attempts": event["attempts"],
                "last_error_sha256": (
                    hashlib.sha256(previous_error.encode("utf-8")).hexdigest()
                    if previous_error
                    else None
                ),
            },
        )
        retry_at = datetime.now(timezone.utc).isoformat()
        if not outbox_db.retry_dead_letter(connection, event_id, retry_at):
            raise ServiceError(409, "outbox event is no longer dead-lettered")
        save_case(connection, case)
        audit_outbox_id = enqueue_outbox(
            connection,
            case.id,
            "ACC",
            "outbox_retry_requested",
            {
                "case_id": case.id,
                "outbox_id": event_id,
                "audit_hash": audit_entry["hash"],
            },
        )
        retried = outbox_db.event_for_id(connection, event_id)
    return {
        **retried,
        "audit_seq": audit_entry["seq"],
        "audit_outbox_id": audit_outbox_id,
    }


def sync_case(
    connection: sqlite3.Connection,
    case_id: str,
    adapter: str,
    event_type: str,
) -> dict:
    with transaction(connection):
        case = load_case(connection, case_id)
        if case is None:
            raise ServiceError(404, "case not found")
        adapter_class = SYNC_ADAPTERS.get(adapter.lower())
        if adapter_class is None:
            raise ServiceError(400, "unknown adapter")
        event_id = adapter_class(connection).emit(
            case_id, event_type,
            {"case_id": case_id, "state": case.state.value},
        )
    return {"outbox_id": event_id}
