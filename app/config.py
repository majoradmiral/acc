"""Configuration values that still require formal confirmation.

Nothing here is a legal decision; these are demo defaults. The Super Council
must confirm periods, labels and official names before real cases.
"""
from __future__ import annotations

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
