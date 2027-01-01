"""Thin FastAPI routes delegating to the ACC service layer."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from functools import wraps
import sqlite3

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.control_plane.routes import router as control_plane_router
from app.auth import Principal, demo_identity_provider, identity_provider
from app.config import OUTBOX_MAX_BATCH_SIZE
from app.db import get_db
from app.domain.complaints import Ground, OrderType
from app.domain.jurisdiction import JurisdictionOutcome
from app.domain.ledger import Direction
from app.domain.registry import FormLanguage, IntakeChannel
from app.domain.state_machine import Role
from app.services import (
    appeal,
    cases,
    certificates,
    charge_sheet,
    complaints,
    enforcement,
    evidence,
    integration,
    investigation,
    handoff,
    jurisdiction,
    ledger,
    orders,
    reference,
    registry,
    right_of_reply,
    sanctions,
)
from app.services.errors import ServiceError

PUBLIC_PATHS = {
    "/auth/demo",
    "/grounds",
    "/reference/contact",
    "/reference/orders",
    "/docs",
    "/openapi.json",
    "/redoc",
}


def require_identity(
    request: Request,
    authorization: str | None = Header(default=None),
) -> Principal | None:
    if request.url.path in PUBLIC_PATHS:
        return None
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="authenticated session required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization.removeprefix("Bearer ").strip()
    principal = identity_provider.authenticate(token)
    if principal is None:
        raise HTTPException(
            status_code=401,
            detail="session is invalid or expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    request.state.principal = principal
    return principal


app = FastAPI(
    title="ACC Workbench",
    version="0.1.0",
    dependencies=[Depends(require_identity)],
)
app.include_router(control_plane_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _translate_errors(func):
    """Translate expected service failures into the same HTTP responses."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    return wrapper


class TransitionRequest(BaseModel):
    action: str
    actor_id: str
    actor_role: Role


class GuardRequest(BaseModel):
    guard: str
    actor_id: str
    actor_role: Role


class LedgerEntryRequest(BaseModel):
    tx_date: date
    amount: Decimal
    direction: Direction
    description: str
    source_evidence_id: str
    source_page: int | None = None
    ocr_confidence: float | None = None
    human_verified: bool = False


class ComplaintRequest(BaseModel):
    case_id: str | None = None
    complainant_name: str
    complainant_email: str
    complainant_phone: str
    respondent_advocate: str
    respondent_firm: str
    grounds: list[Ground]
    summary: str
    remedy_requested: str
    requested_amount: Decimal | None = None


class RegistryComplaintRequest(BaseModel):
    case_id: str | None = None
    complainant_name: str
    complainant_email: str | None = None
    complainant_phone: str | None = None
    respondent_advocate: str
    respondent_firm: str = ""
    grounds: list[Ground] = Field(default_factory=list)
    summary: str
    remedy_requested: str
    requested_amount: Decimal | None = None


class RegistryReceiptRequest(BaseModel):
    channel: IntakeChannel
    received_at: datetime
    form_language: FormLanguage
    form_signed: bool
    filed_on_behalf: bool
    authorization_received: bool | None = None
    documents_received: list[str] = Field(default_factory=list)
    file_reference_number: str
    tracking_number: str
    physical_docket_location: str | None = None


class HelpFormModel(BaseModel):
    model_config = {"extra": "forbid"}


class HelpFormNameRequest(HelpFormModel):
    surname: str | None = None
    first_name: str | None = None
    other_names: str | None = None
    title: str | None = None
    identification_type: str | None = None
    identification_number: str | None = None


class HelpFormAddressRequest(HelpFormModel):
    postal_address: str | None = None
    postcode: str | None = None
    town: str | None = None
    building: str | None = None
    street: str | None = None
    county: str | None = None
    sub_county: str | None = None
    division: str | None = None
    location: str | None = None
    sub_location: str | None = None


class HelpFormContactsRequest(HelpFormModel):
    mobile: str | None = None
    office: str | None = None
    home: str | None = None
    email: str | None = None


class HelpFormFilerRequest(HelpFormModel):
    name: HelpFormNameRequest = Field(default_factory=HelpFormNameRequest)
    postal_address: str | None = None
    physical_address: HelpFormAddressRequest = Field(default_factory=HelpFormAddressRequest)
    contacts: HelpFormContactsRequest = Field(default_factory=HelpFormContactsRequest)


class HelpFormRepresentedPersonRequest(HelpFormModel):
    full_name: str | None = None
    postal_address: str | None = None
    reason: str | None = None
    authorized_to_act: bool | None = None


class HelpFormAdvocateRequest(HelpFormModel):
    name: HelpFormNameRequest = Field(default_factory=HelpFormNameRequest)
    firm_name: str | None = None
    firm_size: str | None = None
    postal_address: str | None = None
    postcode: str | None = None
    town: str | None = None
    physical_address: HelpFormAddressRequest = Field(default_factory=HelpFormAddressRequest)
    contacts: HelpFormContactsRequest = Field(default_factory=HelpFormContactsRequest)


class HelpFormClientMatterRequest(HelpFormModel):
    first_contact_date: str | None = None
    last_contact_date: str | None = None
    complaint_raised_in_writing: bool | None = None
    raised_with: str | None = None
    correspondence_enclosed: bool | None = None
    why_not_raised_in_writing: str | None = None
    advocate_file_reference: str | None = None
    first_raised_date: str | None = None
    advocate_stopped_acting: bool | None = None
    last_contact_details: str | None = None
    fee_note_received: bool | None = None
    written_fee_agreement: bool | None = None
    no_written_fee_agreement_understanding: str | None = None
    fees_paid: bool | None = None
    amount_paid: str | None = None
    receipts_issued: bool | None = None
    taken_to_court_for_fees: str | None = None
    fee_proceedings_date: str | None = None


class HelpFormNewAdvocateRequest(HelpFormModel):
    instructed: bool | None = None
    name: HelpFormNameRequest = Field(default_factory=HelpFormNameRequest)
    firm_name: str | None = None
    postal_address: str | None = None
    postcode: str | None = None
    physical_address: HelpFormAddressRequest = Field(default_factory=HelpFormAddressRequest)
    contacts: HelpFormContactsRequest = Field(default_factory=HelpFormContactsRequest)
    date_instructed: str | None = None
    may_contact: bool | None = None


class HelpFormWorkDetailsRequest(HelpFormModel):
    work_description: str | None = None
    status: str | None = None
    suit_filed: bool | None = None
    suit_number: str | None = None
    court: str | None = None
    parties: str | None = None
    stage: str | None = None
    court_documents: list[str] = Field(default_factory=list)


class HelpFormEstateDetailsRequest(HelpFormModel):
    estate_matter: bool | None = None
    deceased_name: str | None = None
    date_of_death: str | None = None
    administrators: str | None = None
    is_beneficiary: bool | None = None
    other_beneficiaries: str | None = None


class HelpFormRoadAccidentDetailsRequest(HelpFormModel):
    road_accident_matter: bool | None = None
    persons_injured_or_killed: str | None = None
    insured_or_defendant: str | None = None
    insurer: str | None = None
    policy_number: str | None = None
    claim_number: str | None = None
    settlement_amount: str | None = None
    amount_paid_to_beneficiary: str | None = None


class RegistryHelpFormRequest(HelpFormModel):
    schema_version: int = 1
    filer: HelpFormFilerRequest = Field(default_factory=HelpFormFilerRequest)
    represented_person: HelpFormRepresentedPersonRequest = Field(
        default_factory=HelpFormRepresentedPersonRequest
    )
    respondent_advocate: HelpFormAdvocateRequest = Field(
        default_factory=HelpFormAdvocateRequest
    )
    relationship_to_advocate: str | None = None
    other_relationship: str | None = None
    client_matter: HelpFormClientMatterRequest = Field(
        default_factory=HelpFormClientMatterRequest
    )
    new_advocate: HelpFormNewAdvocateRequest = Field(
        default_factory=HelpFormNewAdvocateRequest
    )
    work_details: HelpFormWorkDetailsRequest = Field(
        default_factory=HelpFormWorkDetailsRequest
    )
    estate_details: HelpFormEstateDetailsRequest = Field(
        default_factory=HelpFormEstateDetailsRequest
    )
    road_accident_details: HelpFormRoadAccidentDetailsRequest = Field(
        default_factory=HelpFormRoadAccidentDetailsRequest
    )
    complaint_description: str | None = None
    requested_remedies: list[str] = Field(default_factory=list)
    documents_requested_back: list[str] = Field(default_factory=list)
    other_remedy_details: str | None = None
    declaration_date: str | None = None


class RegistryIntakeRequest(BaseModel):
    complaint: RegistryComplaintRequest
    receipt: RegistryReceiptRequest
    help_form: RegistryHelpFormRequest | None = None


class HandoffRequest(BaseModel):
    model_config = {"extra": "forbid"}
    to_division: Role
    reason: str


class HandoffRejectRequest(BaseModel):
    model_config = {"extra": "forbid"}
    reason: str


class OrderRequest(BaseModel):
    order_type: OrderType
    rationale: str
    issued_by: str
    actor_role: Role = Role.INVESTIGATOR
    amount: Decimal | None = None


class CertificateRequest(BaseModel):
    advocate_name: str
    roll_number: str
    issued_by: str
    status: str = "GOOD_STANDING"
    valid_until: date | None = None


class NoticeServiceRequest(BaseModel):
    served_at: datetime
    served_by: str
    method: str
    proof_reference: str
    actor_id: str
    actor_role: Role


class AdvocateReplyRequest(BaseModel):
    advocate_id: str
    advocate_name: str
    received_at: datetime
    summary: str
    document_reference: str
    actor_id: str
    actor_role: Role


class ReplyExtensionRequest(BaseModel):
    extended_to: datetime
    reason: str
    actor_id: str
    actor_role: Role


class ReplyReviewRequest(BaseModel):
    reviewed_at: datetime
    reviewed_by: str
    notes: str
    actor_id: str
    actor_role: Role


class JurisdictionDecisionRequest(BaseModel):
    outcome: JurisdictionOutcome
    rationale: str
    checked_by: str
    checked_at: datetime
    checks: list[str]
    referral_body: str | None = None
    actor_id: str
    actor_role: Role


class ChargeCountRequest(BaseModel):
    provision: str
    particulars: str
    evidence_refs: list[str]


class ChargeSheetDraftRequest(BaseModel):
    counts: list[ChargeCountRequest]
    prepared_by: str
    prepared_at: datetime
    notes: str | None = None
    actor_id: str
    actor_role: Role


class FileChargesRequest(BaseModel):
    actor_id: str
    actor_role: Role


class SanctionRequest(BaseModel):
    kind: str
    summary: str
    amount: Decimal | None = None
    duration_days: int | None = None
    imposed_by: str
    imposed_at: datetime
    ruling_reference: str
    actor_id: str
    actor_role: Role


class RecoveryRequest(BaseModel):
    action: str
    amount_recovered: Decimal
    recovered_at: datetime
    reference: str
    recorded_by: str
    actor_id: str
    actor_role: Role


class ContemptReferralRequest(BaseModel):
    grounds: str
    referred_to: str
    referred_at: datetime
    approved_by: str
    evidence_refs: list[str]
    actor_id: str
    actor_role: Role


class AppealFilingRequest(BaseModel):
    filed_by: str
    filed_by_kind: str
    filed_at: datetime
    grounds: str
    case_number: str
    actor_id: str
    actor_role: Role


class AppealStayRequest(BaseModel):
    approved_by: str
    approved_at: datetime
    conditions: str
    order_reference: str
    actor_id: str
    actor_role: Role


class AppealOutcomeRequest(BaseModel):
    outcome: str
    decided_by: str
    decided_at: datetime
    ruling_reference: str
    summary: str
    actor_id: str
    actor_role: Role


class InvestigationFindingsRequest(BaseModel):
    outcome: str
    summary: str
    evidence_refs: list[str]
    prepared_by: str
    prepared_at: datetime
    actor_id: str
    actor_role: Role


class NoCaseRequest(BaseModel):
    rationale: str
    grounds: list[str]
    decided_by: str
    decided_at: datetime
    actor_id: str
    actor_role: Role


CONTACT = reference.CONTACT


class DemoSessionRequest(BaseModel):
    role: Role


@app.post("/auth/demo")
def create_demo_session(body: DemoSessionRequest) -> dict:
    token, principal = demo_identity_provider.create_session(body.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": demo_identity_provider.lifetime_seconds,
        "actor": {"subject": principal.subject, "role": principal.role.value},
        "simulation_only": True,
    }


@app.get("/auth/me")
def get_demo_identity(
    principal: Principal = Depends(require_identity),
) -> dict:
    return {
        "subject": principal.subject,
        "role": principal.role.value,
        "simulation_only": True,
    }


@app.post("/cases")
@_translate_errors
def create_case(
    case_id: str = Query(..., min_length=1),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return cases.create_case(conn, case_id)


# Week 1 API names retained alongside the shorter /cases routes.
@app.post("/complaints")
@_translate_errors
def create_complaint(
    case_id: str = Query(..., min_length=1),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return create_case(case_id, conn)


@app.get("/complaints/{case_id}")
@_translate_errors
def get_complaint(case_id: str, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    return get_case(case_id, conn)


@app.post("/complaints/intake")
@_translate_errors
def file_complaint(
    body: ComplaintRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return complaints.file_complaint(conn, **body.model_dump())


@app.post("/registry/intake", status_code=201)
@_translate_errors
def record_registry_intake(
    body: RegistryIntakeRequest,
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return registry.receive_complaint(
        conn,
        complaint=body.complaint.model_dump(exclude={"case_id"}),
        receipt=body.receipt.model_dump(),
        actor_id=principal.subject,
        actor_role=principal.role,
        help_form=(
            body.help_form.model_dump(exclude_none=True)
            if body.help_form is not None else None
        ),
    )


@app.get("/cases/{case_id}/registry")
@_translate_errors
def get_registry_receipt(
    case_id: str,
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return registry.get_receipt(conn, case_id, principal.role)


@app.get("/complaints/{case_id}/details")
@_translate_errors
def get_complaint_details(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return complaints.get_complaint_details(conn, case_id)


@app.get("/cases")
@_translate_errors
def list_cases(conn: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    return cases.list_cases(conn)


@app.post("/cases/{case_id}/handoffs", status_code=201)
@_translate_errors
def request_case_handoff(
    case_id: str,
    body: HandoffRequest,
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return handoff.request_handoff(
        conn,
        case_id,
        to_division=body.to_division,
        reason=body.reason,
        actor_id=principal.subject,
        actor_role=principal.role,
    )


@app.post("/cases/{case_id}/handoffs/{handoff_id}/accept")
@_translate_errors
def accept_case_handoff(
    case_id: str,
    handoff_id: int,
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return handoff.accept_handoff(
        conn,
        case_id,
        handoff_id,
        actor_id=principal.subject,
        actor_role=principal.role,
    )


@app.post("/cases/{case_id}/handoffs/{handoff_id}/reject")
@_translate_errors
def reject_case_handoff(
    case_id: str,
    handoff_id: int,
    body: HandoffRejectRequest,
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return handoff.reject_handoff(
        conn,
        case_id,
        handoff_id,
        reason=body.reason,
        actor_id=principal.subject,
        actor_role=principal.role,
    )


@app.get("/cases/{case_id}/handoffs")
@_translate_errors
def list_case_handoffs(
    case_id: str,
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    return handoff.get_case_handoffs(conn, case_id, principal.role)


@app.get("/management/queues")
@_translate_errors
def list_management_queues(
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return handoff.management_queues(conn, principal.role, principal.subject)


@app.get("/grounds")
@_translate_errors
def list_grounds() -> list[dict]:
    return reference.list_grounds()


@app.get("/reference/contact")
@_translate_errors
def get_contact() -> dict:
    return reference.get_contact()


@app.post("/cases/{case_id}/orders")
@_translate_errors
def issue_order(
    case_id: str,
    body: OrderRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return orders.issue_order(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/orders")
@_translate_errors
def list_orders(case_id: str, conn: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    return orders.list_orders(conn, case_id)


@app.post("/certificates")
@_translate_errors
def issue_certificate(
    body: CertificateRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return certificates.issue_certificate(conn, **body.model_dump())


@app.get("/certificates")
@_translate_errors
def list_certificates(conn: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    return certificates.list_certificates(conn)


@app.get("/certificates/{number}")
@_translate_errors
def get_certificate(number: str, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    return certificates.get_certificate(conn, number)


@app.get("/reference/orders")
@_translate_errors
def list_order_types() -> list[dict]:
    return reference.list_order_types()


@app.get("/cases/{case_id}")
@_translate_errors
def get_case(case_id: str, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    return cases.get_case(conn, case_id)


@app.post("/cases/{case_id}/guards")
@_translate_errors
def add_guard(
    case_id: str,
    body: GuardRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return cases.add_guard(conn, case_id, body.guard, body.actor_id, body.actor_role)


@app.post("/cases/{case_id}/transitions")
@_translate_errors
def apply_transition(
    case_id: str,
    body: TransitionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return cases.apply_transition(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/ledger")
@_translate_errors
def get_ledger(case_id: str, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    return ledger.get_ledger(conn, case_id)


@app.post("/cases/{case_id}/ledger")
@_translate_errors
def add_entry(
    case_id: str,
    body: LedgerEntryRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return ledger.add_entry(conn, case_id, **body.model_dump())


@app.post("/complaints/{case_id}/ledger")
@_translate_errors
def add_complaint_entry(
    case_id: str,
    body: LedgerEntryRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return add_entry(case_id, body, conn)


@app.post("/ledger/{entry_id}/verify")
@_translate_errors
def verify_entry(
    entry_id: str,
    case_id: str,
    verified_by: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return ledger.verify_entry(conn, entry_id, case_id, verified_by)


@app.get("/complaints/{case_id}/reconcile")
@_translate_errors
def reconcile_complaint(case_id: str, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    return get_ledger(case_id, conn)


@app.post("/complaints/{case_id}/transition")
@_translate_errors
def transition_complaint(
    case_id: str,
    body: TransitionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return apply_transition(case_id, body, conn)


@app.post("/cases/{case_id}/evidence")
@_translate_errors
def upload_evidence(
    case_id: str,
    evidence_id: str = Query(...),
    uploaded_by: str = Query(...),
    file: UploadFile = File(...),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return evidence.upload_evidence(
        conn, case_id, evidence_id, uploaded_by,
        file.filename or "unnamed", file.file.read(),
    )


@app.get("/cases/{case_id}/evidence")
@_translate_errors
def list_evidence(case_id: str, conn: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    return evidence.list_evidence(conn, case_id)


@app.post("/cases/{case_id}/evidence/{evidence_id}/verify")
@_translate_errors
def verify_evidence(
    case_id: str,
    evidence_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return evidence.verify_evidence(conn, case_id, evidence_id)


@app.post("/complaints/{case_id}/evidence")
@_translate_errors
def upload_complaint_evidence(
    case_id: str,
    evidence_id: str = Query(...),
    uploaded_by: str = Query(...),
    file: UploadFile = File(...),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return upload_evidence(case_id, evidence_id, uploaded_by, file, conn)


@app.post("/cases/{case_id}/evidence/{evidence_id}/ocr")
@_translate_errors
def run_ocr(
    case_id: str,
    evidence_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return evidence.run_ocr(conn, case_id, evidence_id)


@app.get("/cases/{case_id}/ocr")
@_translate_errors
def list_ocr_jobs(case_id: str, conn: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    return evidence.list_ocr_jobs(conn, case_id)


@app.get("/events")
@_translate_errors
def list_events(
    case_id: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    return integration.list_events(conn, case_id)


@app.get("/outbox/stats")
@_translate_errors
def get_outbox_stats(
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return integration.outbox_stats(conn, principal.role)


@app.post("/outbox/process")
@_translate_errors
def process_outbox(
    limit: int | None = Query(default=None, ge=1, le=OUTBOX_MAX_BATCH_SIZE),
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return integration.process_outbox(conn, principal.role, limit)


@app.post("/outbox/{event_id}/retry")
@_translate_errors
def retry_outbox_event(
    event_id: int,
    principal: Principal = Depends(require_identity),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return integration.retry_event(
        conn,
        event_id,
        actor_id=principal.subject,
        actor_role=principal.role,
    )


@app.post("/cases/{case_id}/sync")
@_translate_errors
def sync_case(
    case_id: str,
    adapter: str,
    event_type: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return integration.sync_case(conn, case_id, adapter, event_type)


# --- Right of reply to notice ------------------------------------------------

@app.post("/cases/{case_id}/notice/service")
@_translate_errors
def record_notice_service(
    case_id: str,
    body: NoticeServiceRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return right_of_reply.record_service(conn, case_id, **body.model_dump())


@app.post("/cases/{case_id}/reply")
@_translate_errors
def record_advocate_reply(
    case_id: str,
    body: AdvocateReplyRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return right_of_reply.record_reply(conn, case_id, **body.model_dump())


@app.post("/cases/{case_id}/reply/extension")
@_translate_errors
def record_reply_extension(
    case_id: str,
    body: ReplyExtensionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return right_of_reply.grant_extension(conn, case_id, **body.model_dump())


@app.post("/cases/{case_id}/reply/review")
@_translate_errors
def record_reply_review(
    case_id: str,
    body: ReplyReviewRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return right_of_reply.review_reply(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/reply")
@_translate_errors
def get_reply_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return right_of_reply.get_status(conn, case_id)


# Week 1-style aliases retained for complaint-centric clients.
@app.post("/complaints/{case_id}/notice/service")
@_translate_errors
def record_complaint_notice_service(
    case_id: str,
    body: NoticeServiceRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_notice_service(case_id, body, conn)


@app.post("/complaints/{case_id}/reply")
@_translate_errors
def record_complaint_advocate_reply(
    case_id: str,
    body: AdvocateReplyRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_advocate_reply(case_id, body, conn)


@app.post("/complaints/{case_id}/reply/extension")
@_translate_errors
def record_complaint_reply_extension(
    case_id: str,
    body: ReplyExtensionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_reply_extension(case_id, body, conn)


@app.post("/complaints/{case_id}/reply/review")
@_translate_errors
def record_complaint_reply_review(
    case_id: str,
    body: ReplyReviewRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_reply_review(case_id, body, conn)


@app.get("/complaints/{case_id}/reply")
@_translate_errors
def get_complaint_reply_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return get_reply_status(case_id, conn)


# --- Jurisdiction screening --------------------------------------------------

@app.post("/cases/{case_id}/jurisdiction")
@_translate_errors
def record_jurisdiction_decision(
    case_id: str,
    body: JurisdictionDecisionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return jurisdiction.record_decision(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/jurisdiction")
@_translate_errors
def get_jurisdiction_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return jurisdiction.get_status(conn, case_id)


# Week 1-style aliases retained for complaint-centric clients.
@app.post("/complaints/{case_id}/jurisdiction")
@_translate_errors
def record_complaint_jurisdiction_decision(
    case_id: str,
    body: JurisdictionDecisionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_jurisdiction_decision(case_id, body, conn)


@app.get("/complaints/{case_id}/jurisdiction")
@_translate_errors
def get_complaint_jurisdiction_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return get_jurisdiction_status(case_id, conn)


# --- Charge-sheet draft ------------------------------------------------------

@app.post("/cases/{case_id}/charge-sheet/draft")
@_translate_errors
def create_charge_sheet_draft(
    case_id: str,
    body: ChargeSheetDraftRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return charge_sheet.create_draft(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/charge-sheet")
@_translate_errors
def get_charge_sheet_draft(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return charge_sheet.get_draft(conn, case_id)


@app.post("/cases/{case_id}/charge-sheet/file")
@_translate_errors
def file_charge_sheet(
    case_id: str,
    body: FileChargesRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return charge_sheet.file_charges(conn, case_id, **body.model_dump())


# Week 1-style aliases retained for complaint-centric clients.
@app.post("/complaints/{case_id}/charge-sheet/draft")
@_translate_errors
def create_complaint_charge_sheet_draft(
    case_id: str,
    body: ChargeSheetDraftRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return create_charge_sheet_draft(case_id, body, conn)


@app.get("/complaints/{case_id}/charge-sheet")
@_translate_errors
def get_complaint_charge_sheet_draft(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return get_charge_sheet_draft(case_id, conn)


@app.post("/complaints/{case_id}/charge-sheet/file")
@_translate_errors
def file_complaint_charge_sheet(
    case_id: str,
    body: FileChargesRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return file_charge_sheet(case_id, body, conn)


# --- Sanctions and disposal --------------------------------------------------

@app.post("/cases/{case_id}/sanctions")
@_translate_errors
def record_sanction(
    case_id: str,
    body: SanctionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return sanctions.record_sanction(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/sanctions")
@_translate_errors
def list_sanctions(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return sanctions.list_sanctions(conn, case_id)


# Week 1-style aliases retained for complaint-centric clients.
@app.post("/complaints/{case_id}/sanctions")
@_translate_errors
def record_complaint_sanction(
    case_id: str,
    body: SanctionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_sanction(case_id, body, conn)


@app.get("/complaints/{case_id}/sanctions")
@_translate_errors
def list_complaint_sanctions(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return list_sanctions(case_id, conn)


# --- Enforcement, recovery and contempt -------------------------------------

@app.post("/cases/{case_id}/enforcement/recovery")
@_translate_errors
def record_recovery(
    case_id: str,
    body: RecoveryRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return enforcement.record_recovery(conn, case_id, **body.model_dump())


@app.post("/cases/{case_id}/enforcement/contempt")
@_translate_errors
def record_contempt_referral(
    case_id: str,
    body: ContemptReferralRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return enforcement.record_contempt_referral(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/enforcement")
@_translate_errors
def get_enforcement_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return enforcement.get_status(conn, case_id)


# Week 1-style aliases retained for complaint-centric clients.
@app.post("/complaints/{case_id}/enforcement/recovery")
@_translate_errors
def record_complaint_recovery(
    case_id: str,
    body: RecoveryRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_recovery(case_id, body, conn)


@app.post("/complaints/{case_id}/enforcement/contempt")
@_translate_errors
def record_complaint_contempt_referral(
    case_id: str,
    body: ContemptReferralRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_contempt_referral(case_id, body, conn)


@app.get("/complaints/{case_id}/enforcement")
@_translate_errors
def get_complaint_enforcement_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return get_enforcement_status(case_id, conn)


# --- 14-day appeal -----------------------------------------------------------

@app.post("/cases/{case_id}/appeal/filing")
@_translate_errors
def record_appeal_filing(
    case_id: str,
    body: AppealFilingRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return appeal.record_filing(conn, case_id, **body.model_dump())


@app.post("/cases/{case_id}/appeal/stay")
@_translate_errors
def record_appeal_stay(
    case_id: str,
    body: AppealStayRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return appeal.record_stay(conn, case_id, **body.model_dump())


@app.post("/cases/{case_id}/appeal/outcome")
@_translate_errors
def record_appeal_outcome(
    case_id: str,
    body: AppealOutcomeRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return appeal.record_outcome(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/appeal")
@_translate_errors
def get_appeal_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return appeal.get_status(conn, case_id)


# Week 1-style aliases retained for complaint-centric clients.
@app.post("/complaints/{case_id}/appeal/filing")
@_translate_errors
def record_complaint_appeal_filing(
    case_id: str,
    body: AppealFilingRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_appeal_filing(case_id, body, conn)


@app.post("/complaints/{case_id}/appeal/stay")
@_translate_errors
def record_complaint_appeal_stay(
    case_id: str,
    body: AppealStayRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_appeal_stay(case_id, body, conn)


@app.post("/complaints/{case_id}/appeal/outcome")
@_translate_errors
def record_complaint_appeal_outcome(
    case_id: str,
    body: AppealOutcomeRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_appeal_outcome(case_id, body, conn)


@app.get("/complaints/{case_id}/appeal")
@_translate_errors
def get_complaint_appeal_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return get_appeal_status(case_id, conn)


# --- Investigation findings and no-case decision -----------------------------

@app.post("/cases/{case_id}/investigation/findings")
@_translate_errors
def record_investigation_findings(
    case_id: str,
    body: InvestigationFindingsRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return investigation.record_findings(conn, case_id, **body.model_dump())


@app.post("/cases/{case_id}/investigation/no-case")
@_translate_errors
def record_no_case_decision(
    case_id: str,
    body: NoCaseRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return investigation.record_no_case(conn, case_id, **body.model_dump())


@app.get("/cases/{case_id}/investigation")
@_translate_errors
def get_investigation_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return investigation.get_status(conn, case_id)


# Week 1-style aliases retained for complaint-centric clients.
@app.post("/complaints/{case_id}/investigation/findings")
@_translate_errors
def record_complaint_investigation_findings(
    case_id: str,
    body: InvestigationFindingsRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_investigation_findings(case_id, body, conn)


@app.post("/complaints/{case_id}/investigation/no-case")
@_translate_errors
def record_complaint_no_case_decision(
    case_id: str,
    body: NoCaseRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return record_no_case_decision(case_id, body, conn)


@app.get("/complaints/{case_id}/investigation")
@_translate_errors
def get_complaint_investigation_status(
    case_id: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return get_investigation_status(case_id, conn)
