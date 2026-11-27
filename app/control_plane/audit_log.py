"""Interaction log for Plane C agents.

Records every agent interaction: query, sources cited, draft output, human
edits, safety flags, model latency and cost. This is the audit trail the
Super Council uses for oversight and incident review.
"""
from __future__ import annotations

from app.control_plane import db


def log_interaction(
    connection,
    *,
    actor_id: str,
    actor_role: str,
    agent: str,
    agent_version: str,
    query: str,
    sources_cited: list[dict],
    draft_output: str | None = None,
    human_edits: str | None = None,
    final_action: str | None = None,
    safety_flags: list[str] | None = None,
    model_latency_ms: int | None = None,
    cost_cents: int | None = None,
) -> int:
    return db.log_interaction(
        connection,
        actor_id=actor_id,
        actor_role=actor_role,
        agent=agent,
        agent_version=agent_version,
        query=query,
        sources_cited=sources_cited,
        draft_output=draft_output,
        human_edits=human_edits,
        final_action=final_action,
        safety_flags=safety_flags or [],
        model_latency_ms=model_latency_ms,
        cost_cents=cost_cents,
    )


def list_interaction_logs(connection, limit: int = 100) -> list[dict]:
    return db.list_interaction_logs(connection, limit=limit)
