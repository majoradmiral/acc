"""Case assignment checks for read-only assistance-agent requests."""
from __future__ import annotations

from dataclasses import dataclass
import re
import sqlite3

from app.db.handoff import load_assignment
from app.domain.state_machine import Role
from app.services.errors import ServiceError

CASE_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
AUTHORIZED_ORA_TASKS = frozenset(
    {
        "case_summary",
        "evidence_checklist",
        "ledger_explanation",
        "deadline_review",
    }
)


@dataclass(frozen=True)
class AuthorizedAgentScope:
    case_id: str
    task: str
    actor_id: str


def authorize_investigator_agent_scope(
    connection: sqlite3.Connection,
    *,
    case_id: str,
    task: str,
    actor_id: str,
    actor_role: Role,
) -> AuthorizedAgentScope:
    """Authorize a bounded agent task for the investigator assigned to a case."""
    if not CASE_ID_PATTERN.fullmatch(case_id):
        raise ServiceError(422, "invalid case identifier")
    if task not in AUTHORIZED_ORA_TASKS:
        raise ServiceError(422, "unsupported agent task")
    if actor_role is not Role.INVESTIGATOR or not actor_id.strip():
        raise ServiceError(403, "role cannot use the officer research agent")

    exists = connection.execute(
        "SELECT 1 FROM cases WHERE id = ?",
        (case_id,),
    ).fetchone()
    if exists is None:
        raise ServiceError(404, "case not found")

    assignment = load_assignment(connection, case_id)
    if (
        assignment is None
        or assignment["division"] != Role.INVESTIGATOR.value
        or assignment["officer"] != actor_id
    ):
        raise ServiceError(403, "case is not assigned to this investigator")

    return AuthorizedAgentScope(
        case_id=case_id,
        task=task,
        actor_id=actor_id,
    )
