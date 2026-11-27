"""Agent charter and prompt/model registry (Plane C).

Provides the CRUD surface over ``cp_charters`` and ``cp_prompt_registry`` used
by the control-plane API and the tool broker.
"""
from __future__ import annotations

from app.control_plane import db


def register_charter(
    connection,
    *,
    id: str,
    agent: str,
    version: str,
    content: str,
    purpose: str | None = None,
    allowed_tools: list[str] | None = None,
    forbidden_acts: list[str] | None = None,
    escalation_path: str | None = None,
) -> dict:
    db.save_charter(
        connection,
        id=id,
        agent=agent,
        version=version,
        content=content,
        purpose=purpose,
        allowed_tools=allowed_tools or [],
        forbidden_acts=forbidden_acts or [],
        escalation_path=escalation_path,
    )
    return db.get_charter(connection, agent, version)


def list_charters(connection) -> list[dict]:
    return db.list_charters(connection)


def get_charter(connection, agent: str, version: str) -> dict | None:
    return db.get_charter(connection, agent, version)


def register_prompt_version(
    connection,
    *,
    id: str,
    agent: str,
    version: str,
    prompt_hash: str,
    prompt_text: str,
    model_id: str,
    data_residency: str,
    approved_by: str | None = None,
    eval_score: float | None = None,
    eval_report_link: str | None = None,
    rollback_target: str | None = None,
) -> dict:
    db.save_prompt_version(
        connection,
        id=id,
        agent=agent,
        version=version,
        prompt_hash=prompt_hash,
        prompt_text=prompt_text,
        model_id=model_id,
        data_residency=data_residency,
        approved_by=approved_by,
        eval_score=eval_score,
        eval_report_link=eval_report_link,
        rollback_target=rollback_target,
    )
    return db.get_prompt_version(connection, agent, version)


def list_prompt_versions(connection) -> list[dict]:
    return db.list_prompt_versions(connection)


def get_prompt_version(connection, agent: str, version: str) -> dict | None:
    return db.get_prompt_version(connection, agent, version)


def approve_prompt_version(connection, agent: str, version: str, approved_by: str) -> bool:
    return db.approve_prompt_version(connection, agent, version, approved_by)


def suspend_prompt_version(connection, agent: str, version: str, suspended: bool = True) -> bool:
    return db.suspend_prompt_version(connection, agent, version, suspended)
