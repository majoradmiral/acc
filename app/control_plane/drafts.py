"""Agent draft storage (Plane C).

Drafts hold pointers to case/evidence/audit identifiers only — never case facts
— so the control plane never duplicates the system of record.
"""
from __future__ import annotations

from uuid import uuid4

from app.control_plane import db


def new_draft_id() -> str:
    return f"draft-{uuid4().hex[:12]}"


def save_draft(
    connection,
    *,
    agent: str,
    agent_version: str,
    case_id: str | None = None,
    evidence_id: str | None = None,
    audit_seq: int | None = None,
    pointer_type: str,
    draft_kind: str,
    content: str,
    actor_id: str | None = None,
    id: str | None = None,
) -> dict:
    draft_id = id or new_draft_id()
    db.save_draft(
        connection,
        id=draft_id,
        agent=agent,
        agent_version=agent_version,
        case_id=case_id,
        evidence_id=evidence_id,
        audit_seq=audit_seq,
        pointer_type=pointer_type,
        draft_kind=draft_kind,
        content=content,
        actor_id=actor_id,
    )
    return db.get_draft(connection, draft_id)


def list_drafts(connection) -> list[dict]:
    return db.list_drafts(connection)


def get_draft(connection, draft_id: str) -> dict | None:
    return db.get_draft(connection, draft_id)


def update_draft_status(connection, draft_id: str, status: str) -> bool:
    return db.update_draft_status(connection, draft_id, status)


def draft_pointer_only(draft: dict | None) -> dict | None:
    """Return a draft stripped of any case-fact content, keeping only pointers.

    Used when exposing drafts to contexts that must not see case content
    (e.g. public dashboards). The draft content itself is advisory text produced
    by the agent, not system-of-record data.
    """
    if draft is None:
        return None
    return {
        "id": draft["id"],
        "agent": draft["agent"],
        "agent_version": draft["agent_version"],
        "case_id": draft["case_id"],
        "evidence_id": draft["evidence_id"],
        "audit_seq": draft["audit_seq"],
        "pointer_type": draft["pointer_type"],
        "draft_kind": draft["draft_kind"],
        "status": draft["status"],
        "created_at": draft["created_at"],
        "updated_at": draft["updated_at"],
        "actor_id": draft["actor_id"],
    }

