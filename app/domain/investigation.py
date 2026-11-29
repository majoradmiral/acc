"""Pure investigation findings and no-case decision rules.

Outcome wording and no-case grounds come from config via the service layer. The
domain only validates the records; it performs no database, network or framework
work and makes no statutory decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


INVESTIGATION_FINDINGS_APPROVED = "investigation_findings_approved_by_human"
NO_CASE_DECISION_APPROVED = "no_case_decision_approved_by_human"
NO_CASE_OUTCOME = "NO_CASE"


class InvestigationError(ValueError):
    """Raised when an investigation record is incomplete or malformed."""


@dataclass(frozen=True)
class InvestigationFinding:
    outcome: str
    summary: str
    evidence_refs: tuple[str, ...]
    prepared_by: str
    prepared_at: datetime

    def as_dict(self) -> dict:
        return {
            "outcome": self.outcome,
            "summary": self.summary,
            "evidence_refs": list(self.evidence_refs),
            "prepared_by": self.prepared_by,
            "prepared_at": self.prepared_at.isoformat(),
        }


@dataclass(frozen=True)
class NoCaseDecision:
    rationale: str
    grounds: tuple[str, ...]
    decided_by: str
    decided_at: datetime

    def as_dict(self) -> dict:
        return {
            "rationale": self.rationale,
            "grounds": list(self.grounds),
            "decided_by": self.decided_by,
            "decided_at": self.decided_at.isoformat(),
        }


def validate_finding(
    finding: InvestigationFinding, *, allowed_outcomes: dict[str, str]
) -> None:
    if finding.outcome not in allowed_outcomes:
        raise InvestigationError(f"unknown finding outcome: {finding.outcome}")
    if len(finding.summary.strip()) < 20:
        raise InvestigationError("summary must contain at least 20 characters")
    if not finding.evidence_refs:
        raise InvestigationError("at least one evidence reference is required")
    if any(not ref.strip() for ref in finding.evidence_refs):
        raise InvestigationError("evidence references cannot be blank")
    if not finding.prepared_by.strip():
        raise InvestigationError("prepared_by is required")


def validate_no_case(
    decision: NoCaseDecision, *, allowed_grounds: tuple[str, ...]
) -> None:
    if len(decision.rationale.strip()) < 20:
        raise InvestigationError("rationale must contain at least 20 characters")
    if not decision.grounds:
        raise InvestigationError("at least one no-case ground is required")
    if any(ground not in allowed_grounds for ground in decision.grounds):
        raise InvestigationError(f"unknown no-case ground: {decision.grounds}")
    if len(set(decision.grounds)) != len(decision.grounds):
        raise InvestigationError("no-case grounds must be unique")
    if not decision.decided_by.strip():
        raise InvestigationError("decided_by is required")
