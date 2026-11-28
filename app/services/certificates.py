"""Good-standing certificate validation and persistence orchestration."""
from __future__ import annotations

from datetime import date
import sqlite3
from uuid import uuid4

from app.db import all_certificates, certificate_by_number, save_certificate, transaction
from app.domain.complaints import (
    ComplaintValidationError,
    GoodStandingCertificate,
    utc_now,
)
from app.services.errors import ServiceError


def issue_certificate(
    connection: sqlite3.Connection,
    *,
    advocate_name: str,
    roll_number: str,
    issued_by: str,
    status: str,
    valid_until: date | None,
) -> dict:
    with transaction(connection):
        certificate = GoodStandingCertificate(
            number=f"COGS-{utc_now()[:4]}-{uuid4().hex[:8].upper()}",
            advocate_name=advocate_name,
            roll_number=roll_number,
            issued_by=issued_by,
            issued_at=utc_now(),
            status=status,
            valid_until=valid_until.isoformat() if valid_until else None,
        )
        try:
            certificate.validate()
        except ComplaintValidationError as exc:
            raise ServiceError(400, str(exc)) from exc
        save_certificate(connection, certificate)
    return {
        "number": certificate.number,
        "advocate_name": certificate.advocate_name,
        "roll_number": certificate.roll_number,
        "status": certificate.status,
        "issued_at": certificate.issued_at,
        "valid_until": certificate.valid_until,
    }


def list_certificates(connection: sqlite3.Connection) -> list[dict]:
    return all_certificates(connection)


def get_certificate(connection: sqlite3.Connection, number: str) -> dict:
    certificate = certificate_by_number(connection, number)
    if certificate is None:
        raise ServiceError(404, "certificate not found")
    return {
        "number": certificate.number,
        "advocate_name": certificate.advocate_name,
        "roll_number": certificate.roll_number,
        "issued_by": certificate.issued_by,
        "issued_at": certificate.issued_at,
        "status": certificate.status,
        "valid_until": certificate.valid_until,
    }
