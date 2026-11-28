"""Pure sanction rules for tribunal disposal.

Official sanction wording and limits come from config via the service layer.
The domain validates that a sanction is particularised and cites the ruling.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


RULING_SIGNED = "ruling_signed"


class SanctionError(ValueError):
    """Raised when a sanction is incomplete or exceeds configured limits."""


@dataclass(frozen=True)
class Sanction:
    kind: str
    summary: str
    amount: Decimal | None
    duration_days: int | None
    imposed_by: str
    imposed_at: datetime
    ruling_reference: str

    def as_dict(self) -> dict:
        return {
            "kind": self.kind,
            "summary": self.summary,
            "amount": None if self.amount is None else str(self.amount),
            "duration_days": self.duration_days,
            "imposed_by": self.imposed_by,
            "imposed_at": self.imposed_at.isoformat(),
            "ruling_reference": self.ruling_reference,
        }


def validate_sanction(
    sanction: Sanction,
    *,
    allowed_types: dict[str, str],
    amount_limit: Decimal,
    max_suspension_days: int,
) -> None:
    if sanction.kind not in allowed_types:
        raise SanctionError(f"unknown sanction type: {sanction.kind}")
    if len(sanction.summary.strip()) < 20:
        raise SanctionError("summary must contain at least 20 characters")
    if not sanction.imposed_by.strip():
        raise SanctionError("imposed_by is required")
    if not sanction.ruling_reference.strip():
        raise SanctionError("ruling_reference is required")
    if sanction.amount is not None:
        if sanction.amount <= 0:
            raise SanctionError("amount must be positive when provided")
        if sanction.amount > amount_limit:
            raise SanctionError("amount exceeds the configured sanction limit")
    if sanction.duration_days is not None and sanction.duration_days <= 0:
        raise SanctionError("duration_days must be positive when provided")
    if sanction.kind == "FINE" and sanction.amount is None:
        raise SanctionError("a FINE requires an amount")
    if sanction.kind == "SUSPENSION":
        if sanction.duration_days is None:
            raise SanctionError("a SUSPENSION requires duration_days")
        if sanction.duration_days > max_suspension_days:
            raise SanctionError("suspension exceeds the configured maximum period")
