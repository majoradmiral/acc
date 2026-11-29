"""Pure enforcement, recovery and contempt-referral rules.

Official enforcement action wording comes from config via the service layer.
The domain only validates the records and derives satisfaction from exact
``Decimal`` amounts; it performs no database or framework work.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum


CONTEMPT_REFERRAL_APPROVED = "contempt_referral_approved_by_human"


class EnforcementError(ValueError):
    """Raised when an enforcement record is incomplete or malformed."""


class SatisfactionStatus(str, Enum):
    UNSATISFIED = "UNSATISFIED"
    PARTIAL = "PARTIAL"
    SATISFIED = "SATISFIED"


@dataclass(frozen=True)
class RecoveryRecord:
    action: str
    amount_recovered: Decimal
    recovered_at: datetime
    reference: str
    recorded_by: str

    def as_dict(self) -> dict:
        return {
            "action": self.action,
            "amount_recovered": str(self.amount_recovered),
            "recovered_at": self.recovered_at.isoformat(),
            "reference": self.reference,
            "recorded_by": self.recorded_by,
        }


@dataclass(frozen=True)
class ContemptReferral:
    grounds: str
    referred_to: str
    referred_at: datetime
    approved_by: str
    evidence_refs: tuple[str, ...]

    def as_dict(self) -> dict:
        return {
            "grounds": self.grounds,
            "referred_to": self.referred_to,
            "referred_at": self.referred_at.isoformat(),
            "approved_by": self.approved_by,
            "evidence_refs": list(self.evidence_refs),
        }


def validate_recovery(
    record: RecoveryRecord, *, allowed_actions: dict[str, str]
) -> None:
    if record.action not in allowed_actions:
        raise EnforcementError(f"unknown enforcement action: {record.action}")
    if record.amount_recovered <= 0:
        raise EnforcementError("amount_recovered must be positive")
    if not record.reference.strip():
        raise EnforcementError("reference is required")
    if not record.recorded_by.strip():
        raise EnforcementError("recorded_by is required")


def validate_referral(referral: ContemptReferral) -> None:
    if len(referral.grounds.strip()) < 20:
        raise EnforcementError("grounds must contain at least 20 characters")
    if not referral.referred_to.strip():
        raise EnforcementError("referred_to is required")
    if not referral.approved_by.strip():
        raise EnforcementError("approved_by is required")
    if not referral.evidence_refs:
        raise EnforcementError("at least one evidence reference is required")
    if any(not ref.strip() for ref in referral.evidence_refs):
        raise EnforcementError("evidence references cannot be blank")


def satisfaction_status(ordered: Decimal, recovered: Decimal) -> SatisfactionStatus:
    """Derive satisfaction from the amounts owed and recovered."""
    if ordered <= 0:
        return SatisfactionStatus.SATISFIED
    if recovered <= 0:
        return SatisfactionStatus.UNSATISFIED
    if recovered >= ordered:
        return SatisfactionStatus.SATISFIED
    return SatisfactionStatus.PARTIAL
