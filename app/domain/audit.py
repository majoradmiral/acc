"""Hash-chained audit entries for events that are not state transitions.

Uses ``Case._hash`` so these entries remain compatible with
``Case.verify_audit()``. ``state_machine.py`` is intentionally unchanged.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.domain.state_machine import Case


def append_audit_event(
    case: Case,
    *,
    action: str,
    actor_id: str,
    actor_role: str,
    at: datetime | None = None,
    details: dict | None = None,
) -> dict:
    """Append a hash-chained audit entry without changing case state."""
    at = at or datetime.now(timezone.utc)
    payload = {
        "seq": len(case.audit) + 1,
        "case_id": case.id,
        "action": action,
        "from": case.state.value,
        "to": case.state.value,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "at": at.isoformat(),
        "guards": sorted(case.flags),
    }
    if details is not None:
        payload["details"] = details
    payload["prev_hash"] = case.audit[-1]["hash"] if case.audit else "0" * 64
    payload["hash"] = Case._hash(payload)
    case.audit.append(payload)
    return payload
