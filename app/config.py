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

# TO CONFIRM — enforcement action wording with state counsel.
ENFORCEMENT_ACTIONS: dict[str, str] = {
    "DEMAND": "Demand for payment (official wording to confirm)",
    "GARNISHMENT": "Garnishment order (official wording to confirm)",
    "EXECUTION": "Execution against assets (official wording to confirm)",
    "CIVIL_SUIT": "Recovery by civil suit (official wording to confirm)",
    "VOLUNTARY": "Voluntary payment (official wording to confirm)",
}

# TO CONFIRM — appeal period and official wording with state counsel.
# The case deadline itself is derived by the frozen state machine.
APPEAL_PERIOD_DAYS = 14
APPEAL_ACTOR_KINDS: tuple[str, ...] = ("ADVOCATE", "COMPLAINANT")
APPEAL_OUTCOMES: dict[str, str] = {
    "UPHELD": "Appeal upheld (official wording to confirm)",
    "OVERTURNED": "Sanction overturned on appeal (official wording to confirm)",
    "REMITTED": "Matter remitted to the Tribunal (official wording to confirm)",
    "WITHDRAWN": "Appeal withdrawn (official wording to confirm)",
    "DISMISSED": "Appeal dismissed (official wording to confirm)",
}

# TO CONFIRM — investigation finding wording and no-case grounds with state counsel.
FINDING_OUTCOMES: dict[str, str] = {
    "NO_CASE": "No case disclosed (official wording to confirm)",
    "SUBSTANTIATED": "Complaint substantiated (official wording to confirm)",
}
NO_CASE_GROUNDS: tuple[str, ...] = (
    "insufficient_evidence",
    "outside_mandate",
    "no_advocate_client_relationship",
    "withdrawn_by_complainant",
)

# TO CONFIRM — ADR (IHADR) suitability, terms and breach wording with state counsel.
ADR_SUITABILITY_LABEL = "ADR suitability confirmed (official wording to confirm)"
ADR_SETTLEMENT_LABEL = "Settlement terms recorded (official wording to confirm)"
ADR_BREACH_LABEL = "ADR breach recorded (official wording to confirm)"
# TO CONFIRM — maximum days an ADR process may run before it is deemed failed.
ADR_MAX_DAYS = 90
# TO CONFIRM — breach consequence options.
ADR_BREACH_CONSEQUENCES: tuple[str, ...] = (
    "return_to_investigation",
    "refer_to_tribunal",
    "enforce_settlement",
)

# Operational defaults for the local outbox processor; tune and monitor them
# against the production adapter SLA before deployment.
OUTBOX_MAX_ATTEMPTS = 5
OUTBOX_RETRY_BASE_SECONDS = 30
OUTBOX_RETRY_MAX_SECONDS = 3600
OUTBOX_PROCESSING_LEASE_SECONDS = 300
OUTBOX_DEFAULT_BATCH_SIZE = 25
OUTBOX_MAX_BATCH_SIZE = 100

# TO CONFIRM — OCR quality gates and preprocessing thresholds with operations.
OCR_BLUR_REJECT_VARIANCE = 100.0
OCR_DARK_MEAN_THRESHOLD = 35.0
OCR_BRIGHT_MEAN_THRESHOLD = 235.0
