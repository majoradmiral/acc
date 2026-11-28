"""Pure charge-sheet draft rules.

Official provision wording comes from config via the service layer. The domain
validates that each count is particularised and evidence-linked before a human
may approve and file it.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ChargeSheetError(ValueError):
    """Raised when a charge-sheet draft is incomplete or malformed."""


class ChargeSheetStatus(str, Enum):
    DRAFT = "DRAFT"
    FILED = "FILED"


@dataclass(frozen=True)
class ChargeCount:
    provision: str
    particulars: str
    evidence_refs: tuple[str, ...]

    def as_dict(self) -> dict:
        return {
            "provision": self.provision,
            "particulars": self.particulars,
            "evidence_refs": list(self.evidence_refs),
        }


@dataclass(frozen=True)
class ChargeSheetDraft:
    counts: tuple[ChargeCount, ...]
    prepared_by: str
    prepared_at: datetime
    notes: str | None = None


def validate_draft(
    draft: ChargeSheetDraft, *, allowed_provisions: dict[str, str]
) -> None:
    if not draft.counts:
        raise ChargeSheetError("at least one charge count is required")
    if not draft.prepared_by.strip():
        raise ChargeSheetError("prepared_by is required")
    seen: set[tuple[str, str]] = set()
    for count in draft.counts:
        if count.provision not in allowed_provisions:
            raise ChargeSheetError(f"unknown charge provision: {count.provision}")
        if len(count.particulars.strip()) < 20:
            raise ChargeSheetError("particulars must contain at least 20 characters")
        if not count.evidence_refs:
            raise ChargeSheetError("each count requires at least one evidence reference")
        if any(not ref.strip() for ref in count.evidence_refs):
            raise ChargeSheetError("evidence references cannot be blank")
        key = (count.provision, count.particulars.strip())
        if key in seen:
            raise ChargeSheetError("duplicate charge count")
        seen.add(key)
