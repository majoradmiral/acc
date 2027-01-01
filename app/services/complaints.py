"""Complaint intake and complaint-detail orchestration."""
from __future__ import annotations

import sqlite3

from app.db import load_case, load_complaint, save_case, save_complaint, transaction
from app.domain.complaints import (
    Complaint,
    ComplaintValidationError,
    Ground,
    generate_case_id,
    utc_now,
)
from app.domain.state_machine import Case
from app.services.errors import ServiceError


def file_complaint(
    connection: sqlite3.Connection,
    *,
    case_id: str | None,
    complainant_name: str,
    complainant_email: str,
    complainant_phone: str,
    respondent_advocate: str,
    respondent_firm: str,
    grounds: list[Ground],
    summary: str,
    remedy_requested: str,
    requested_amount,
) -> dict:
    """File a formal complaint (ACC Help Form data) and open a case file."""
    with transaction(connection):
        case, complaint = create_complaint_record(
            connection,
            case_id=case_id,
            complainant_name=complainant_name,
            complainant_email=complainant_email,
            complainant_phone=complainant_phone,
            respondent_advocate=respondent_advocate,
            respondent_firm=respondent_firm,
            grounds=grounds,
            summary=summary,
            remedy_requested=remedy_requested,
            requested_amount=requested_amount,
        )
    return {
        "id": case.id,
        "state": case.state.value,
        "flags": sorted(case.flags),
        "required_documents": complaint.required_documents(),
        "submitted_at": complaint.submitted_at,
    }


def create_complaint_record(
    connection: sqlite3.Connection,
    *,
    case_id: str | None,
    complainant_name: str,
    complainant_email: str | None,
    complainant_phone: str | None,
    respondent_advocate: str,
    respondent_firm: str,
    grounds: list[Ground],
    summary: str,
    remedy_requested: str,
    requested_amount,
    require_ground: bool = True,
    allow_missing_contact: bool = False,
) -> tuple[Case, Complaint]:
    """Create a case and complaint inside the caller's transaction."""
    case_id = (case_id or generate_case_id()).strip()
    if load_case(connection, case_id):
        raise ServiceError(409, "case already exists")
    complaint = Complaint(
        case_id=case_id,
        complainant_name=complainant_name,
        complainant_email=complainant_email,
        complainant_phone=complainant_phone,
        respondent_advocate=respondent_advocate,
        respondent_firm=respondent_firm,
        grounds=tuple(grounds),
        summary=summary,
        remedy_requested=remedy_requested,
        requested_amount=requested_amount,
        submitted_at=utc_now(),
    )
    try:
        complaint.validate(
            require_ground=require_ground,
            allow_missing_contact=allow_missing_contact,
        )
    except ComplaintValidationError as exc:
        raise ServiceError(400, str(exc)) from exc
    case = Case(case_id)
    save_case(connection, case)
    save_complaint(connection, complaint)
    return case, complaint


def get_complaint_details(connection: sqlite3.Connection, case_id: str) -> dict:
    complaint = load_complaint(connection, case_id)
    if complaint is None:
        raise ServiceError(404, "complaint not found")
    evidence = connection.execute(
        "SELECT id, filename, uploaded_at FROM evidence WHERE case_id = ? ORDER BY uploaded_at",
        (case_id,),
    ).fetchall()
    return {
        "case_id": case_id,
        "complainant": {
            "name": complaint.complainant_name,
            "email": complaint.complainant_email,
            "phone": complaint.complainant_phone,
        },
        "respondent": {
            "advocate": complaint.respondent_advocate,
            "firm": complaint.respondent_firm,
        },
        "grounds": [ground.value for ground in complaint.grounds],
        "summary": complaint.summary,
        "remedy_requested": complaint.remedy_requested,
        "requested_amount": (
            str(complaint.requested_amount) if complaint.requested_amount is not None else None
        ),
        "submitted_at": complaint.submitted_at,
        "required_documents": complaint.required_documents(),
        "documents_on_file": [dict(row) for row in evidence],
    }
