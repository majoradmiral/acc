"""Tool broker for Plane C assistance agents.

Enforces the per-agent tool allowlist defined in ``agents/README.md``
(Shared tool contract). Agents are advisory only: the broker controls which
system-of-record actions each agent may invoke through the control plane.
"""
from __future__ import annotations

from app.domain.state_machine import Role

# Shared tool contract (mirrors agents/README.md §2).
# Each agent maps to the set of system-of-record tools it may invoke.
AGENT_TOOL_ALLOWLIST: dict[str, frozenset[str]] = {
    "CHA": frozenset(
        {
            "GET /grounds",
            "GET /reference/contact",
            "GET /cases/{id}",
            "GET /complaints/{id}/details",
            "GET /cases/{id}/ledger",
            "POST /complaints/intake",
        }
    ),
    "ORA": frozenset(
        {
            "GET /grounds",
            "GET /reference/contact",
            "GET /cases/{id}",
            "GET /complaints/{id}/details",
            "GET /cases/{id}/ledger",
            "GET /cases/{id}/orders",
        }
    ),
    # ARA is advisory: it reads accessibility tool output and writes draft
    # findings to Plane C. It never touches system-of-record case facts.
    "ARA": frozenset(
        {
            "GET /control-plane/drafts",
            "a11y:scan",
            "a11y:report",
        }
    ),
    # DWA is a system/background agent: it reads case deadlines directly from
    # the database via the service layer and writes drafts to Plane C. It does
    # not invoke system-of-record API tools, so its allowlist is empty.
    "DWA": frozenset(),
}

# Tools that require explicit human confirmation before any agent may invoke.
HUMAN_CONFIRM_REQUIRED: frozenset[str] = frozenset({"POST /complaints/intake"})

# Statutory write actions that no agent may ever perform (human-only).
FORBIDDEN_FOR_ALL_AGENTS: frozenset[str] = frozenset(
    {
        "POST /cases/{id}/transitions",
        "POST /cases/{id}/orders",
    }
)


class ToolBrokerError(PermissionError):
    """Raised when an agent requests a disallowed tool."""


def is_allowed(agent: str, tool: str) -> bool:
    """Return True if ``agent`` may invoke ``tool`` per the allowlist."""
    if tool in FORBIDDEN_FOR_ALL_AGENTS:
        return False
    allowed = AGENT_TOOL_ALLOWLIST.get(agent, frozenset())
    return tool in allowed


def requires_human_confirmation(tool: str) -> bool:
    """Return True if ``tool`` needs explicit human confirmation before use."""
    return tool in HUMAN_CONFIRM_REQUIRED


def check(agent: str, tool: str, *, human_confirmed: bool = False) -> None:
    """Raise ``ToolBrokerError`` if ``agent`` may not invoke ``tool``.

    Parameters
    ----------
    agent:
        Agent identifier (e.g. ``"CHA"`` or ``"ORA"``).
    tool:
        System-of-record tool (e.g. ``"GET /cases/{id}"``).
    human_confirmed:
        Whether a human has explicitly confirmed the action (required for
        ``POST /complaints/intake``).
    """
    if not is_allowed(agent, tool):
        raise ToolBrokerError(
            f"agent {agent!r} is not permitted to invoke {tool!r}"
        )
    if requires_human_confirmation(tool) and not human_confirmed:
        raise ToolBrokerError(
            f"{tool!r} requires explicit human confirmation before agent use"
        )


def role_for_agent(agent: str) -> Role | None:
    """Map an agent identifier to the closest system-of-record Role, if any.

    Agents do not hold statutory roles; this is a convenience for logging and
    scope hints only.
    """
    mapping = {"CHA": Role.COMPLAINANT, "ORA": Role.INVESTIGATOR}
    return mapping.get(agent)
