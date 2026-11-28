"""Deterministic client-funds ledger. No floats or AI in financial calculations."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


OCR_CONFIDENCE_THRESHOLD = 0.90
ROUND_SUM_UNIT = Decimal("50000")
DELAY_DAYS = 30


class Direction(str, Enum):
    RECEIVED_FROM_CLIENT = "RECEIVED_FROM_CLIENT"
    DISBURSED_ON_BEHALF = "DISBURSED_ON_BEHALF"
    REFUNDED_TO_CLIENT = "REFUNDED_TO_CLIENT"
    FEES_RETAINED = "FEES_RETAINED"
    UNEXPLAINED_WITHDRAWAL = "UNEXPLAINED_WITHDRAWAL"


@dataclass(frozen=True)
class Entry:
    tx_date: date
    amount: Decimal
    direction: Direction
    description: str
    source_evidence_id: str
    source_page: int | None = None
    ocr_confidence: float | None = None
    human_verified: bool = False

    @property
    def counts(self) -> bool:
        return self.human_verified or self.ocr_confidence is None or self.ocr_confidence >= OCR_CONFIDENCE_THRESHOLD


def reconcile(entries: list[Entry], settlement_date: date | None = None) -> dict:
    for entry in entries:
        if not isinstance(entry.amount, Decimal):
            raise ValueError("amount must be a Decimal")
        if entry.amount <= 0:
            raise ValueError("amounts must be positive; direction carries the sign")
        if not entry.source_evidence_id:
            raise ValueError("every entry needs a source_evidence_id")

    counted = [entry for entry in entries if entry.counts]
    pending = [entry for entry in entries if not entry.counts]

    def total(direction: Direction) -> Decimal:
        return sum((entry.amount for entry in counted if entry.direction == direction), Decimal("0"))

    received = total(Direction.RECEIVED_FROM_CLIENT)
    accounted = (
        total(Direction.DISBURSED_ON_BEHALF)
        + total(Direction.REFUNDED_TO_CLIENT)
        + total(Direction.FEES_RETAINED)
    )
    gap = received - accounted

    red_flags: list[tuple] = []
    for entry in counted:
        if entry.direction == Direction.UNEXPLAINED_WITHDRAWAL:
            red_flags.append(("UNEXPLAINED_WITHDRAWAL", entry))
        if (entry.direction in (Direction.UNEXPLAINED_WITHDRAWAL, Direction.FEES_RETAINED)
                and entry.amount % ROUND_SUM_UNIT == 0):
            red_flags.append(("ROUND_SUM", entry))
        if settlement_date and entry.direction == Direction.RECEIVED_FROM_CLIENT:
            if (entry.tx_date - settlement_date).days > DELAY_DAYS:
                red_flags.append(("LATE_RECEIPT_AFTER_SETTLEMENT", entry))

    if settlement_date:
        paid = [
            entry for entry in counted
            if entry.direction in (Direction.DISBURSED_ON_BEHALF, Direction.REFUNDED_TO_CLIENT)
        ]
        cutoff = settlement_date.toordinal() + DELAY_DAYS
        if received > 0 and (not paid or min(entry.tx_date.toordinal() for entry in paid) > cutoff):
            red_flags.append(("DELAYED_DISBURSEMENT", None))

    complete = not pending
    return {
        "received": received,
        "accounted": accounted,
        "unaccounted_gap": gap,
        "pending_review": pending,
        "red_flags": red_flags,
        "complete": complete,
        "needs_human_review": bool(pending),
        "status": "UNACCOUNTED_FUNDS" if gap > 0 else "ACCOUNTED",
    }
