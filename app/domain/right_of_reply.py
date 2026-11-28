"""Pure right-of-reply rules for advocate notice.

No database, network or framework access. Statutory periods are passed in
from config by the service layer and are marked TO CONFIRM there.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


NOTICE_SERVICE_CONFIRMED = "notice_service_confirmed_by_human"
REPLY_EXTENSION_APPROVED = "reply_extension_approved_by_human"
ADVOCATE_REPLY_REVIEWED = "advocate_reply_reviewed_by_human"


class RightOfReplyError(ValueError):
    """Raised when right-of-reply data is incomplete or out of order."""


class ReplyStatus(str, Enum):
    AWAITING_SERVICE = "AWAITING_SERVICE"
    AWAITING_REPLY = "AWAITING_REPLY"
    REPLY_RECEIVED = "REPLY_RECEIVED"
    EXTENDED = "EXTENDED"
    REVIEWED = "REVIEWED"


@dataclass(frozen=True)
class Actor:
    """An actor outside the case Role enum (the advocate is not an officer)."""

    kind: str
    id: str

    def as_dict(self) -> dict:
        return {"kind": self.kind, "id": self.id}


@dataclass(frozen=True)
class NoticeService:
    served_at: datetime
    served_by: str
    method: str
    proof_reference: str


@dataclass(frozen=True)
class AdvocateReply:
    advocate_id: str
    advocate_name: str
    received_at: datetime
    summary: str
    document_reference: str
    actor: Actor

    def as_dict(self) -> dict:
        return {
            "advocate_id": self.advocate_id,
            "advocate_name": self.advocate_name,
            "received_at": self.received_at.isoformat(),
            "summary": self.summary,
            "document_reference": self.document_reference,
            "actor": self.actor.as_dict(),
        }


@dataclass(frozen=True)
class ReplyExtension:
    extended_to: datetime
    reason: str


@dataclass(frozen=True)
class ReplyReview:
    reviewed_at: datetime
    reviewed_by: str
    notes: str


def response_due_date(served_at: datetime, response_days: int) -> datetime:
    """Compute the advocate response deadline from the date of service."""
    if response_days <= 0:
        raise RightOfReplyError("response_days must be positive")
    return served_at + timedelta(days=response_days)


def validate_notice_service(service: NoticeService) -> None:
    for label, value in (
        ("served_by", service.served_by),
        ("method", service.method),
        ("proof_reference", service.proof_reference),
    ):
        if not value.strip():
            raise RightOfReplyError(f"{label} is required")


def validate_reply(reply: AdvocateReply) -> None:
    for label, value in (
        ("advocate_id", reply.advocate_id),
        ("advocate_name", reply.advocate_name),
        ("summary", reply.summary),
        ("document_reference", reply.document_reference),
    ):
        if not value.strip():
            raise RightOfReplyError(f"{label} is required")


def validate_extension(extension: ReplyExtension, current_due: datetime) -> None:
    if extension.extended_to <= current_due:
        raise RightOfReplyError("extended_to must be later than the current deadline")
    if not extension.reason.strip():
        raise RightOfReplyError("reason is required")


def validate_review(review: ReplyReview) -> None:
    if not review.reviewed_by.strip():
        raise RightOfReplyError("reviewed_by is required")
    if not review.notes.strip():
        raise RightOfReplyError("notes are required")
