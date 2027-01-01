"""Intake, guidance, direct-order and good-standing API checks."""
from decimal import Decimal

import pytest

from app.domain.complaints import (
    COMPENSATION_LIMIT,
    Complaint,
    ComplaintValidationError,
    Ground,
    Order,
    OrderValidationError,
    OrderType,
    utc_now,
)
from app.domain.state_machine import Role


def sample_complaint() -> Complaint:
    return Complaint(
        case_id="C-TEST-INTAKE",
        complainant_name="Jane client",
        complainant_email="jane@example.com",
        complainant_phone="+254700000009",
        respondent_advocate="Advocate Omondi",
        respondent_firm="Omondi & Co",
        grounds=(Ground.CLIENT_FUNDS, Ground.FEES),
        summary="The advocate received client funds but has not remitted them or explained the fees.",
        remedy_requested="Surrender funds and itemized fee note",
        requested_amount=Decimal("90000"),
        submitted_at=utc_now(),
    )


def intake_payload() -> dict:
    return {
        "complainant_name": "Jane client",
        "complainant_email": "jane@example.com",
        "complainant_phone": "+254700000009",
        "respondent_advocate": "Advocate Omondi",
        "respondent_firm": "Omondi & Co",
        "grounds": [Ground.CLIENT_FUNDS.value, Ground.FEES.value],
        "summary": "The advocate received client funds but has not remitted them or explained the fees.",
        "remedy_requested": "Surrender funds and itemized fee note",
        "requested_amount": 90000,
    }


def test_complaint_validation_and_required_documents():
    complaint = sample_complaint()
    complaint.validate()
    documents = complaint.required_documents()
    assert "Copy of the completed ACC Help Form" in documents
    assert "Receipts and bank statements showing money paid to the advocate" in documents
    assert "Itemized fee note or invoice" in documents

    bad = Complaint(**{**complaint.__dict__, "summary": "too short"})
    with pytest.raises(ComplaintValidationError):
        bad.validate()


def test_order_limits_and_roles():
    order = Order(
        case_id="C-TEST-INTAKE",
        order_type=OrderType.COMPENSATION,
        rationale="Funds were retained without an itemized fee note.",
        issued_by="state-counsel",
        amount=COMPENSATION_LIMIT,
        issued_at=utc_now(),
    )
    order.validate(Role.INVESTIGATOR)

    too_much = Order(**{**order.__dict__, "amount": COMPENSATION_LIMIT + 1})
    with pytest.raises(OrderValidationError):
        too_much.validate(Role.INVESTIGATOR)
    with pytest.raises(OrderValidationError):
        order.validate(Role.COMPLAINANT)


def test_intake_and_details_endpoints(client):
    response = client.post("/complaints/intake", json=intake_payload())
    assert response.status_code == 200
    body = response.json()
    case_id = body["id"]
    assert case_id.startswith("ACC-")
    assert body["state"] == "SUBMITTED"
    assert "Itemized fee note or invoice" in body["required_documents"]

    details = client.get(f"/complaints/{case_id}/details")
    assert details.status_code == 200
    assert details.json()["respondent"]["advocate"] == "Advocate Omondi"
    assert len(details.json()["grounds"]) == 2

    cases = client.get("/cases")
    assert case_id in [case["id"] for case in cases.json()]

    bad = client.post("/complaints/intake", json={**intake_payload(), "summary": "short"})
    assert bad.status_code == 400
    missing_phone = client.post(
        "/complaints/intake",
        json={**intake_payload(), "complainant_phone": ""},
    )
    assert missing_phone.status_code == 400
    missing_email = client.post(
        "/complaints/intake",
        json={**intake_payload(), "complainant_email": ""},
    )
    assert missing_email.status_code == 400


def test_guidance_and_contact_endpoints(client):
    grounds = client.get("/grounds")
    assert grounds.status_code == 200
    assert all(item["required_documents"] for item in grounds.json())

    contact = client.get("/reference/contact")
    assert contact.json()["email"] == "acc@ag.go.ke"
    assert "Section 53(1)" in contact.json()["legal_basis"]

    order_types = client.get("/reference/orders")
    assert any(item["code"] == OrderType.COMPENSATION.value for item in order_types.json())


def test_direct_order_endpoint_enforces_cap(client):
    case_id = "C-GOLDEN"
    payload = {
        "order_type": OrderType.COMPENSATION.value,
        "rationale": "Client funds were retained after written demand.",
        "issued_by": "state-counsel",
        "actor_role": Role.INVESTIGATOR.value,
        "amount": 100001,
    }
    assert client.post(f"/cases/{case_id}/orders", json=payload).status_code == 400

    allowed = client.post(f"/cases/{case_id}/orders", json={**payload, "amount": 100000})
    assert allowed.status_code == 200
    assert allowed.json()["amount"] == "100000"

    denied = client.post(f"/cases/{case_id}/orders", json={
        **payload, "amount": 1000, "actor_role": Role.COMPLAINANT.value,
    })
    assert denied.status_code == 400

    orders = client.get(f"/cases/{case_id}/orders")
    assert len(orders.json()) == 1


def test_certificate_issue_and_lookup(client):
    response = client.post("/certificates", json={
        "advocate_name": "Advocate Omondi",
        "roll_number": "1234/2020",
        "issued_by": "registry-officer",
    })
    assert response.status_code == 200
    number = response.json()["number"]

    found = client.get(f"/certificates/{number}")
    assert found.status_code == 200
    assert found.json()["advocate_name"] == "Advocate Omondi"
    assert client.get("/certificates/UNKNOWN").status_code == 404
