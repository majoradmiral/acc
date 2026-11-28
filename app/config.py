"""Configuration values that still require formal confirmation.

Nothing here is a legal decision; these are demo defaults. The Super Council
must confirm periods, labels and official names before real cases.
"""
from __future__ import annotations

from decimal import Decimal

# TO CONFIRM with ACC registry / state counsel.
NOTICE_RESPONSE_DAYS = 14

# TO CONFIRM — label used for the advocate as an actor (not a case Role).
ADVOCATE_ACTOR_KIND = "ADVOCATE"

# TO CONFIRM — jurisdiction screening basis and check codes from the registry.
JURISDICTION_LEGAL_BASIS = "Section 53(1) of the Advocates Act (Cap. 16)"
JURISDICTION_CHECKS: tuple[str, ...] = (
    "advocate_on_lsk_roll",
    "complaint_against_advocate",
    "ground_within_ACC_mandate",
)

# TO CONFIRM — charge provisions and official wording with state counsel.
# Codes are stable demo identifiers; the exact statutory sections are pending.
CHARGE_PROVISIONS: dict[str, str] = {
    "CLIENT_FUNDS": "Failure to account for client funds (Advocates Act — section to confirm)",
    "UNREASONABLE_FEES": "Unreasonable or unitemized fees (Advocates Act — section to confirm)",
    "FILE_RELEASE": "Refusal to release a client file (Advocates Act — section to confirm)",
    "PROFESSIONAL_MISCONDUCT": "Other professional misconduct (Advocates Act — section to confirm)",
}

# TO CONFIRM — sanction wording and limits with state counsel.
SANCTION_TYPES: dict[str, str] = {
    "REPRIMAND": "Reprimand (official wording to confirm)",
    "FINE": "Fine (official wording to confirm)",
    "SUSPENSION": "Suspension from practice (official wording to confirm)",
    "REMOVAL": "Removal from the roll (official wording to confirm)",
    "COSTS": "Payment of costs (official wording to confirm)",
}
SANCTION_AMOUNT_LIMIT = Decimal("100000")  # TO CONFIRM — maximum monetary sanction
SANCTION_MAX_SUSPENSION_DAYS = 365  # TO CONFIRM — maximum suspension period
