"""Pure division handoff rules for moving a case between ACC divisions.

No database, network or framework access. Statutory periods are passed in from
config by the service layer and are marked TO CONFIRM there.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum

from app.domain.state_machine import Role

# Divisions that can hold and hand off a case. These mirror the case-handling
# Roles in app/domain/state_machine.py. SUPERADMIN oversees all divisions but
# does not hold cases itself.
DIVISION_ORDER = (
    Role.REGISTRY,
    Role.INVESTIGATOR,
    Role.ADR_OFFICER,
    Role.PROSECUTOR,
    Role.TRIBUNAL,
    Role.ENFORCEMENT,
)
DIVISIONS: frozenset[Role] = frozenset(DIVISION_ORDER)


class HandoffError(ValueError):
    """Raised when handoff data is incomplete or out of order."""


class HandoffStatus(str, Enum):
    REQUESTED = "REQUESTED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class Handoff:
    case_id: str
    from_division: Role
    to_division: Role
    reason: str
    requested_by: str
    requested_at: datetime
    accepted_by: str | None = None
    accepted_at: datetime | None = None
    status: HandoffStatus = HandoffStatus.REQUESTED
    rejection_reason: str | None = None
    rejected_by: str | None = None
    rejected_at: datetime | None = None

    def as_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "from_division": self.from_division.value,
            "to_division": self.to_division.value,
            "reason": self.reason,
            "requested_by": self.requested_by,
            "requested_at": self.requested_at.isoformat(),
            "accepted_by": self.accepted_by,
            "accepted_at": (
                self.accepted_at.isoformat() if self.accepted_at else None
            ),
            "status": self.status.value,
            "rejection_reason": self.rejection_reason,
            "rejected_by": self.rejected_by,
            "rejected_at": (
                self.rejected_at.isoformat() if self.rejected_at else None
            ),
        }


def validate_request(handoff: Handoff) -> None:
    if not handoff.case_id.strip():
        raise HandoffError("case_id is required")
    if handoff.from_division not in DIVISIONS:
        raise HandoffError(f"unknown from division: {handoff.from_division.value}")
    if handoff.to_division not in DIVISIONS:
        raise HandoffError(f"unknown to division: {handoff.to_division.value}")
    if handoff.from_division == handoff.to_division:
        raise HandoffError("a handoff must be to a different division")
    if not handoff.reason.strip():
        raise HandoffError("handoff reason is required")
    if not handoff.requested_by.strip():
        raise HandoffError("requested_by is required")


def can_accept(status: HandoffStatus) -> bool:
    """Only a requested handoff may be accepted or rejected."""
    return status is HandoffStatus.REQUESTED


def decide_handoff(
    handoff: Handoff,
    *,
    actor_id: str,
    actor_role: Role,
    accepted: bool,
    at: datetime,
    rejection_reason: str | None = None,
) -> Handoff:
    if not can_accept(handoff.status):
        raise HandoffError("handoff has already been decided")
    if actor_role is not handoff.to_division:
        raise HandoffError("only the receiving division may decide this handoff")
    if not actor_id.strip():
        raise HandoffError("actor_id is required")
    if not accepted and not (rejection_reason or "").strip():
        raise HandoffError("rejection reason is required")
    if accepted:
        return replace(
            handoff,
            status=HandoffStatus.ACCEPTED,
            accepted_by=actor_id,
            accepted_at=at,
        )
    return replace(
        handoff,
        status=HandoffStatus.REJECTED,
        rejection_reason=rejection_reason.strip(),
        rejected_by=actor_id,
        rejected_at=at,
    )
