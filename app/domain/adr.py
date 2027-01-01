"""Pure ADR terms and breach rules for IHADR reconciliation.

No database, network or framework access. Statutory periods are passed in
from config by the service layer and are marked TO CONFIRM there.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

ADR_SUITABILITY_GUARD = "adr_suitability_confirmed_by_human"
SETTLEMENT_TERMS_GUARD = "settlement_terms_recorded"
ADR_BREACH_GUARD = "adr_breach_recorded_by_human"


class AdrError(ValueError):
    """Raised when ADR data is incomplete or out of order."""


class AdrStatus(str, Enum):
    AWAITING_MEDIATOR = "AWAITING_MEDIATOR"
    MEDIATOR_APPOINTED = "MEDIATOR_APPOINTED"
    TERMS_RECORDED = "TERMS_RECORDED"
    TERMS_APPROVED = "TERMS_APPROVED"
    SETTLED = "SETTLED"
    BREACHED = "BREACHED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class MediatorRecord:
    mediator_id: str
    mediator_name: str
    appointed_at: datetime
    appointed_by: str

    def as_dict(self) -> dict:
        return {
            "mediator_id": self.mediator_id,
            "mediator_name": self.mediator_name,
            "appointed_at": self.appointed_at.isoformat(),
            "appointed_by": self.appointed_by,
        }


@dataclass(frozen=True)
class TermsRecord:
    terms_text: str
    agreed_by_complainant: str
    agreed_by_advocate: str
    agreed_at: datetime
    document_reference: str

    def as_dict(self) -> dict:
        return {
            "terms_text": self.terms_text,
            "agreed_by_complainant": self.agreed_by_complainant,
            "agreed_by_advocate": self.agreed_by_advocate,
            "agreed_at": self.agreed_at.isoformat(),
            "document_reference": self.document_reference,
        }


@dataclass(frozen=True)
class BreachRecord:
    breached_at: datetime
    breached_by: str
    breach_description: str
    evidence_reference: str
    reported_by: str

    def as_dict(self) -> dict:
        return {
            "breached_at": self.breached_at.isoformat(),
            "breached_by": self.breached_by,
            "breach_description": self.breach_description,
            "evidence_reference": self.evidence_reference,
            "reported_by": self.reported_by,
        }


def validate_mediator(mediator: MediatorRecord) -> None:
    for label, value in (
        ("mediator_id", mediator.mediator_id),
        ("mediator_name", mediator.mediator_name),
        ("appointed_by", mediator.appointed_by),
    ):
        if not value.strip():
            raise AdrError(f"{label} is required")


def validate_terms(terms: TermsRecord) -> None:
    for label, value in (
        ("terms_text", terms.terms_text),
        ("agreed_by_complainant", terms.agreed_by_complainant),
        ("agreed_by_advocate", terms.agreed_by_advocate),
        ("document_reference", terms.document_reference),
    ):
        if not value.strip():
            raise AdrError(f"{label} is required")


def validate_breach(breach: BreachRecord) -> None:
    for label, value in (
        ("breach_description", breach.breach_description),
        ("evidence_reference", breach.evidence_reference),
        ("reported_by", breach.reported_by),
    ):
        if not value.strip():
            raise AdrError(f"{label} is required")
