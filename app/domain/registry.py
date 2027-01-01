"""Registry receipt metadata for complaints received through ACC channels."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class IntakeChannel(str, Enum):
    PHYSICAL = "PHYSICAL"
    EMAIL = "EMAIL"
    ONLINE = "ONLINE"


class FormLanguage(str, Enum):
    ENGLISH = "ENGLISH"
    KISWAHILI = "KISWAHILI"


class RegistryIntakeError(ValueError):
    """Raised when registry receipt metadata is inconsistent."""


@dataclass(frozen=True)
class RegistryReceipt:
    channel: IntakeChannel
    received_at: datetime
    form_language: FormLanguage
    form_signed: bool
    filed_on_behalf: bool
    authorization_received: bool | None
    documents_received: tuple[str, ...]
    file_reference_number: str
    tracking_number: str
    physical_docket_location: str | None
    received_by: str

    def validate(self) -> None:
        if self.received_at.tzinfo is None or self.received_at.utcoffset() is None:
            raise RegistryIntakeError("received_at must include a timezone")
        if not self.received_by.strip():
            raise RegistryIntakeError("received_by is required")
        if not self.file_reference_number.strip():
            raise RegistryIntakeError("file_reference_number is required")
        if not self.tracking_number.strip():
            raise RegistryIntakeError("tracking_number is required")
        if self.authorization_received and not self.filed_on_behalf:
            raise RegistryIntakeError(
                "authorization_received cannot be true when filed_on_behalf is false"
            )
        if any(not document.strip() for document in self.documents_received):
            raise RegistryIntakeError("documents_received cannot contain blank items")

    @property
    def completion_gaps(self) -> list[str]:
        gaps = []
        if not self.form_signed:
            gaps.append("signed_help_form")
        if self.filed_on_behalf and self.authorization_received is not True:
            gaps.append("written_authorization")
        return gaps

    def as_dict(self) -> dict:
        gaps = self.completion_gaps
        return {
            "channel": self.channel.value,
            "received_at": self.received_at.isoformat(),
            "form_language": self.form_language.value,
            "form_signed": self.form_signed,
            "filed_on_behalf": self.filed_on_behalf,
            "authorization_received": self.authorization_received,
            "documents_received": list(self.documents_received),
            "file_reference_number": self.file_reference_number.strip(),
            "tracking_number": self.tracking_number.strip(),
            "physical_docket_location": (
                self.physical_docket_location.strip()
                if self.physical_docket_location
                else None
            ),
            "received_by": self.received_by.strip(),
            "receipt_status": "ACTION_REQUIRED" if gaps else "READY_FOR_REVIEW",
            "completion_gaps": gaps,
        }
