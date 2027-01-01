"""Authorization gate for bounded Officer Research Agent tasks."""
from __future__ import annotations

import sqlite3

from app.control_plane.tool_broker import check
from app.domain.state_machine import Role
from app.services.agent_scope import (
    AuthorizedAgentScope,
    authorize_investigator_agent_scope,
)

ORA_TASK_TOOLS: dict[str, tuple[str, ...]] = {
    "case_summary": (
        "GET /cases/{id}",
        "GET /complaints/{id}/details",
    ),
    "evidence_checklist": ("GET /complaints/{id}/details",),
    "ledger_explanation": ("GET /cases/{id}/ledger",),
    "deadline_review": ("GET /cases/{id}",),
}


def authorize_ora_task(
    connection: sqlite3.Connection,
    *,
    case_id: str,
    task: str,
    actor_id: str,
    actor_role: Role,
) -> AuthorizedAgentScope:
    """Check both the fixed tool allowlist and current assignment ownership."""
    tools = ORA_TASK_TOOLS.get(task)
    if tools is None:
        return authorize_investigator_agent_scope(
            connection,
            case_id=case_id,
            task=task,
            actor_id=actor_id,
            actor_role=actor_role,
        )
    for tool in tools:
        check("ORA", tool)
    return authorize_investigator_agent_scope(
        connection,
        case_id=case_id,
        task=task,
        actor_id=actor_id,
        actor_role=actor_role,
    )
