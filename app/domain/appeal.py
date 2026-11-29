"""Pure rules for the 14-day appeal window.

Official actor kinds, outcome wording and the appeal period come from config via
the service layer. The domain only validates records and compares the filing
time against the authoritative deadline stored on the case.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


APPEAL_STAY_APPROVED = "appeal_stay_approved_by_human"
APPEAL_OUTCOME_RECORDED = "appeal_outcome_recorded_by_human"


class AppealError(ValueError):
    """Raised when an appeal record is incomplete or malformed."""


@dataclass(frozen=True)
class AppealFiling:
    filed_by: str
    filed_by_kind: str
    filed_at: datetime
    grounds: str
    case_number: str

    def as_dict(self) -> dict:
        return {
            "filed_by": self.filed_by,
            "filed_by_kind": self.filed_by_kind,
            "filed_at": self.filed_at.isoformat(),
            "grounds": self.grounds,
            "case_number": self.case_number,
        }


@dataclass(frozen=True)
class StayOfExecution:
    approved_by: str
    approved_at: datetime
    conditions: str
    order_reference: str

    def as_dict(self) -> dict:
        return {
            "approved_by": self.approved_by,
            "approved_at": self.approved_at.isoformat(),
            "conditions": self.conditions,
            "order_reference": self.order_reference,
        }


@dataclass(frozen=True)
class AppealOutcome:
    outcome: str
    decided_by: str
    decided_at: datetime
    ruling_reference: str
    summary: str

    def as_dict(self) -> dict:
        return {
            "outcome": self.outcome,
            "decided_by": self.decided_by,
            "decided_at": self.decided_at.isoformat(),
            "ruling_reference": self.ruling_reference,
            "summary": self.summary,
        }


def is_timely(filed_at: datetime, deadline: datetime) -> bool:
    """A filing on the deadline itself is still within the appeal window."""
    return filed_at <= deadline


def validate_filing(filing: AppealFiling, *, allowed_kinds: tuple[str, ...]) -> None:
    if not filing.filed_by.strip():
        raise AppealError("filed_by is required")
    if filing.filed_by_kind not in allowed_kinds:
        raise AppealError(f"unknown appellant kind: {filing.filed_by_kind}")
    if len(filing.grounds.strip()) < 20:
        raise AppealError("grounds must contain at least 20 characters")
    if not filing.case_number.strip():
        raise AppealError("case_number is required")


def validate_stay(stay: StayOfExecution) -> None:
    if not stay.approved_by.strip():
        raise AppealError("approved_by is required")
    if len(stay.conditions.strip()) < 20:
        raise AppealError("conditions must contain at least 20 characters")
    if not stay.order_reference.strip():
        raise AppealError("order_reference is required")


def validate_outcome(
    outcome: AppealOutcome, *, allowed_outcomes: dict[str, str]
) -> None:
    if outcome.outcome not in allowed_outcomes:
        raise AppealError(f"unknown appeal outcome: {outcome.outcome}")
    if not outcome.decided_by.strip():
        raise AppealError("decided_by is required")
    if not outcome.ruling_reference.strip():
        raise AppealError("ruling_reference is required")
    if len(outcome.summary.strip()) < 20:
        raise AppealError("summary must contain at least 20 characters")
