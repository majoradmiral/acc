"""Suspension switch for Plane C agents.

Provides the incident-control surface: suspending an agent version keeps the
case system of record live while disabling the agent in the control plane.
"""
from __future__ import annotations

from app.control_plane import db


class SuspensionError(Exception):
    pass


def suspend_agent(
    connection,
    *,
    agent: str,
    agent_version: str,
    reason: str,
    suspended_by: str,
) -> dict:
    """Suspend an agent version (incident control). Raises if already suspended."""
    if db.is_suspended(connection, agent, agent_version):
        raise SuspensionError(f"{agent}/{agent_version} is already suspended")
    db.set_suspension(
        connection,
        agent=agent,
        agent_version=agent_version,
        suspended=True,
        reason=reason,
        suspended_by=suspended_by,
    )
    return db.get_suspension(connection, agent, agent_version)


def reactivate_agent(
    connection,
    *,
    agent: str,
    agent_version: str,
    reason: str | None = None,
    reactivated_by: str | None = None,
) -> dict:
    """Reactivate a suspended agent version."""
    if not db.is_suspended(connection, agent, agent_version):
        raise SuspensionError(f"{agent}/{agent_version} is not suspended")
    db.set_suspension(
        connection,
        agent=agent,
        agent_version=agent_version,
        suspended=False,
        reason=reason,
        suspended_by=reactivated_by,
    )
    return db.get_suspension(connection, agent, agent_version)


def get_suspension(connection, agent: str, agent_version: str) -> dict | None:
    return db.get_suspension(connection, agent, agent_version)


def is_suspended(connection, agent: str, agent_version: str) -> bool:
    return db.is_suspended(connection, agent, agent_version)


def list_suspensions(connection) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM cp_suspension ORDER BY id DESC"
    ).fetchall()
    return [dict(row) for row in rows]
