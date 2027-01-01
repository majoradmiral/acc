"""Complaint intake rules, statutory grounds, and ACC direct-order limits.

The rules here are deterministic and deliberately small: they describe what a
complaint must contain, which documents normally support each ground, and the
KSh 100,000 ceiling on ACC compensation/reimbursement orders. No external
service or model is involved.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
import re

from app.domain.state_machine import Role

COMPENSATION_LIMIT = Decimal("100000")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


class Ground(str, Enum):
    CLIENT_FUNDS = "MISAPPROPRIATION_OR_NON_ACCOUNTING_OF_CLIENT_FUNDS"
    FEES = "UNREASONABLE_OR_UNITEMIZED_FEES"
    FILE_RELEASE = "REFUSAL_OR_DELAY_IN_RELEASE_OF_FILE"
    NEGLIGENCE = "NEGLIGENCE_OR_INCOMPETENCE"
    CONFLICT = "CONFLICT_OF_INTEREST"
    CONFIDENTIALITY = "BREACH_OF_CONFIDENTIALITY"
    OTHER = "OTHER_PROFESSIONAL_MISCONDUCT"


class OrderType(str, Enum):
    SURRENDER_FUNDS = "SURRENDER_UNDISPUTED_CLIENT_FUNDS"
    SURRENDER_PROPERTY = "SURRENDER_CLIENT_PROPERTY"
    ITEMIZED_FEE_NOTE = "ITEMIZED_FEE_NOTE"
    INSPECT_ACCOUNTS = "INSPECT_ACCOUNTS"
    COMPENSATION = "COMPENSATION"
    REIMBURSEMENT = "REIMBURSEMENT"


GROUND_INFO: dict[Ground, dict] = {
    Ground.CLIENT_FUNDS: {
        "title": "Client funds or property not accounted for",
        "description": "Client money or property held by the advocate is missing, mixed, or not remitted on request.",
        "documents": [
            "Fee agreement or engagement letter",
            "Receipts and bank statements showing money paid to the advocate",
            "Written demand for remittance and the advocate's response",
        ],
    },
    Ground.FEES: {
        "title": "Unreasonable or unitemized fees",
        "description": "Fees are excessive, not agreed, or charged without an itemized fee note.",
        "documents": [
            "Fee agreement or engagement letter",
            "Itemized fee note or invoice",
            "Receipts and record of payments made",
        ],
    },
    Ground.FILE_RELEASE: {
        "title": "Refusal or unreasonable delay in releasing a file",
        "description": "The advocate withholds the client's file or documents after instruction ends.",
        "documents": [
            "Termination or withdrawal notice",
            "Written requests for the file and the advocate's replies",
            "List of the documents being withheld",
        ],
    },
    Ground.NEGLIGENCE: {
        "title": "Negligence or incompetence",
        "description": "The matter was handled with a lack of reasonable care or skill.",
        "documents": [
            "Court filings or transaction documents",
            "Correspondence showing the alleged error or omission",
            "Evidence of any loss suffered",
        ],
    },
    Ground.CONFLICT: {
        "title": "Conflict of interest",
        "description": "The advocate acted for opposing interests without informed consent.",
        "documents": [
            "Documents showing the opposing relationship",
            "Engagement letters for both matters",
            "Correspondence about disclosure or consent",
        ],
    },
    Ground.CONFIDENTIALITY: {
        "title": "Breach of confidentiality",
        "description": "Client information was disclosed without authority or justification.",
        "documents": [
            "The disclosure itself or a record of it",
            "Engagement letter showing confidentiality terms",
            "Correspondence complaining of the disclosure",
        ],
    },
    Ground.OTHER: {
        "title": "Other professional misconduct",
        "description": "Any other conduct that may breach the Advocates Act or the Code of Conduct.",
        "documents": [
            "A chronological summary of events",
            "Relevant correspondence and agreements",
            "Any ruling, complaint, or response already issued",
        ],
    },
}

BASE_DOCUMENTS = (
    "Copy of the completed ACC Help Form",
    "Your identity document or proof of authority to act",
    "Any written agreement with the advocate or firm",
)

ORDER_INFO: dict[OrderType, dict] = {
    OrderType.SURRENDER_FUNDS: {
        "title": "Surrender undisputed client funds",
        "requires_amount": False,
        "allowed_roles": frozenset({Role.INVESTIGATOR, Role.ADR_OFFICER, Role.ENFORCEMENT}),
    },
    OrderType.SURRENDER_PROPERTY: {
        "title": "Surrender client property or file",
        "requires_amount": False,
        "allowed_roles": frozenset({Role.INVESTIGATOR, Role.ADR_OFFICER, Role.ENFORCEMENT}),
    },
    OrderType.ITEMIZED_FEE_NOTE: {
        "title": "Provide an itemized fee note",
        "requires_amount": False,
        "allowed_roles": frozenset({Role.INVESTIGATOR, Role.ADR_OFFICER}),
    },
    OrderType.INSPECT_ACCOUNTS: {
        "title": "Inspect the advocate's accounts",
        "requires_amount": False,
        "allowed_roles": frozenset({Role.INVESTIGATOR, Role.ENFORCEMENT}),
    },
    OrderType.COMPENSATION: {
        "title": "Compensation (capped at KSh 100,000)",
        "requires_amount": True,
        "allowed_roles": frozenset({Role.INVESTIGATOR, Role.ADR_OFFICER}),
    },
    OrderType.REIMBURSEMENT: {
        "title": "Reimbursement (capped at KSh 100,000)",
        "requires_amount": True,
        "allowed_roles": frozenset({Role.INVESTIGATOR, Role.ADR_OFFICER}),
    },
}


class ComplaintValidationError(ValueError):
    """Raised when intake data is incomplete or malformed."""


class OrderValidationError(ValueError):
    """Raised when a direct order exceeds ACC powers or is incomplete."""


@dataclass(frozen=True)
class Complaint:
    case_id: str
    complainant_name: str
    complainant_email: str | None
    complainant_phone: str | None
    respondent_advocate: str
    respondent_firm: str
    grounds: tuple[Ground, ...]
    summary: str
    remedy_requested: str
    requested_amount: Decimal | None
    submitted_at: str

    def validate(
        self,
        *,
        require_ground: bool = True,
        allow_missing_contact: bool = False,
    ) -> None:
        for label, value in (
            ("complainant_name", self.complainant_name),
            ("respondent_advocate", self.respondent_advocate),
            ("remedy_requested", self.remedy_requested),
        ):
            if not value.strip():
                raise ComplaintValidationError(f"{label} is required")
        if not allow_missing_contact and (
            not self.complainant_phone or not self.complainant_phone.strip()
        ):
            raise ComplaintValidationError("complainant_phone is required")
        if (
            not allow_missing_contact
            and not self.complainant_email
        ) or (
            self.complainant_email
            and not EMAIL_RE.match(self.complainant_email.strip())
        ):
            raise ComplaintValidationError("complainant_email must be a valid email address")
        if require_ground and not self.grounds:
            raise ComplaintValidationError("at least one ground of misconduct is required")
        if len(self.summary.strip()) < 20:
            raise ComplaintValidationError("summary must contain at least 20 characters")
        if self.requested_amount is not None and self.requested_amount < 0:
            raise ComplaintValidationError("requested_amount cannot be negative")

    def required_documents(self) -> list[str]:
        documents = set(BASE_DOCUMENTS)
        for ground in self.grounds:
            documents.update(GROUND_INFO[ground]["documents"])
        return sorted(documents)


@dataclass(frozen=True)
class Order:
    case_id: str
    order_type: OrderType
    rationale: str
    issued_by: str
    amount: Decimal | None = None
    issued_at: str | None = None

    def validate(self, actor_role: Role) -> None:
        info = ORDER_INFO[self.order_type]
        if actor_role not in info["allowed_roles"]:
            raise OrderValidationError(f"role {actor_role.value} cannot issue {self.order_type.value}")
        if not self.issued_by.strip():
            raise OrderValidationError("issued_by is required")
        if len(self.rationale.strip()) < 10:
            raise OrderValidationError("rationale must contain at least 10 characters")
        if self.amount is not None and self.amount <= 0:
            raise OrderValidationError("amount must be positive when provided")
        if info["requires_amount"] and self.amount is None:
            raise OrderValidationError(f"{self.order_type.value} requires an amount")
        if self.amount is not None and self.amount > COMPENSATION_LIMIT:
            raise OrderValidationError(
                f"ACC compensation and reimbursement orders cannot exceed KSh {COMPENSATION_LIMIT:,}"
            )


@dataclass(frozen=True)
class GoodStandingCertificate:
    number: str
    advocate_name: str
    roll_number: str
    issued_by: str
    issued_at: str
    status: str = "GOOD_STANDING"
    valid_until: str | None = None

    def validate(self) -> None:
        if not self.advocate_name.strip():
            raise ComplaintValidationError("advocate_name is required")
        if not self.roll_number.strip():
            raise ComplaintValidationError("roll_number is required")
        if not self.issued_by.strip():
            raise ComplaintValidationError("issued_by is required")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_case_id(at: datetime | None = None) -> str:
    from uuid import uuid4

    stamp = (at or datetime.now(timezone.utc)).strftime("%Y%m%d")
    return f"ACC-{stamp}-{uuid4().hex[:6].upper()}"
