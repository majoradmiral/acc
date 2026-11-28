"""Pure jurisdiction screening rules.

Statutory labels and screening-check codes come from config via the service
layer; the domain only validates the decision record and maps it to the named
human guard required by the state machine.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


JURISDICTION_CONFIRMED = "jurisdiction_confirmed_by_human"


class JurisdictionError(ValueError):
    """Raised when a screening decision is incomplete or contradictory."""


class JurisdictionOutcome(str, Enum):
    ACCEPTED = "ACCEPTED"
    REDIRECTED = "REDIRECTED"


@dataclass(frozen=True)
class JurisdictionDecision:
    outcome: JurisdictionOutcome
    rationale: str
    checked_by: str
    checked_at: datetime
    checks: tuple[str, ...]
    referral_body: str | None = None

    def as_dict(self) -> dict:
        return {
            "outcome": self.outcome.value,
            "rationale": self.rationale,
            "checked_by": self.checked_by,
            "checked_at": self.checked_at.isoformat(),
            "checks": list(self.checks),
            "referral_body": self.referral_body,
        }


def validate_decision(
    decision: JurisdictionDecision, *, allowed_checks: tuple[str, ...]
) -> None:
    if not isinstance(decision.outcome, JurisdictionOutcome):
        raise JurisdictionError("outcome must be ACCEPTED or REDIRECTED")
    if not decision.rationale.strip():
        raise JurisdictionError("rationale is required")
    if not decision.checked_by.strip():
        raise JurisdictionError("checked_by is required")
    if not decision.checks:
        raise JurisdictionError("at least one screening check is required")
    if len(set(decision.checks)) != len(decision.checks):
        raise JurisdictionError("screening checks must be unique")
    unknown = [check for check in decision.checks if check not in allowed_checks]
    if unknown:
        raise JurisdictionError("unknown screening checks: " + ", ".join(unknown))
    if decision.outcome is JurisdictionOutcome.REDIRECTED:
        if not decision.referral_body or not decision.referral_body.strip():
            raise JurisdictionError("referral_body is required when referring out")
    elif decision.referral_body and decision.referral_body.strip():
        raise JurisdictionError("referral_body is only allowed when referring out")


def decision_flags(decision: JurisdictionDecision) -> set[str]:
    """Both screening outcomes are a human confirmation of jurisdiction."""
    return {JURISDICTION_CONFIRMED}
