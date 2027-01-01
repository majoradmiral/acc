import sqlite3

from app.db import connect
from app.db.migrations import MIGRATIONS


def registry_payload():
    return {
        "complaint": {
            "complainant_name": "Jane Client",
            "complainant_email": "jane@example.com",
            "complainant_phone": "+254700000009",
            "respondent_advocate": "Advocate Omondi",
            "respondent_firm": "Omondi & Co",
            "grounds": ["MISAPPROPRIATION_OR_NON_ACCOUNTING_OF_CLIENT_FUNDS"],
            "summary": "The advocate received client funds but has not accounted for them.",
            "remedy_requested": "Account for and return the client funds",
        },
        "receipt": {
            "channel": "PHYSICAL",
            "received_at": "2027-01-01T10:00:00+03:00",
            "form_language": "ENGLISH",
            "form_signed": True,
            "filed_on_behalf": False,
            "authorization_received": None,
            "documents_received": ["signed_help_form", "identity_copy"],
            "file_reference_number": "ACC/REG/001/2027",
            "tracking_number": "ACC/TRK/001/2027",
            "physical_docket_location": "Registry shelf A-03",
        },
    }


def sign_in_as(client, role):
    response = client.post("/auth/demo", json={"role": role})
    assert response.status_code == 200
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"


def test_registry_receipt_creates_case_and_audited_record(client):
    sign_in_as(client, "REGISTRY")

    response = client.post("/registry/intake", json=registry_payload())

    assert response.status_code == 201, response.text
    data = response.json()
    assert data["id"].startswith("ACC-20270101-")
    assert data["id"] != "ACC/REG/001/2027"
    assert data["file_reference_number"] == "ACC/REG/001/2027"
    assert data["tracking_number"] == "ACC/TRK/001/2027"
    assert data["received_by"] == "demo:registry"
    assert data["receipt_status"] == "READY_FOR_REVIEW"
    assert data["outbox_id"]

    details = client.get(f"/cases/{data['id']}/registry")
    assert details.status_code == 200
    assert details.json()["physical_docket_location"] == "Registry shelf A-03"
    assert details.json()["documents_received"] == ["signed_help_form", "identity_copy"]

    case = client.get(f"/cases/{data['id']}").json()
    assert case["audit"][-1]["action"] == "registry_intake_received"


def test_registry_receipt_records_incomplete_items_without_rejecting(client):
    sign_in_as(client, "REGISTRY")
    payload = registry_payload()
    payload["receipt"].update({
        "filed_on_behalf": True,
        "authorization_received": False,
        "form_signed": False,
    })

    response = client.post("/registry/intake", json=payload)

    assert response.status_code == 201, response.text
    data = response.json()
    assert data["receipt_status"] == "ACTION_REQUIRED"
    assert data["completion_gaps"] == [
        "signed_help_form",
        "written_authorization",
    ]
    assert data["state"] == "SUBMITTED"


def test_only_registry_role_can_record_physical_receipt(client):
    sign_in_as(client, "INVESTIGATOR")

    response = client.post("/registry/intake", json=registry_payload())

    assert response.status_code == 403


def test_registry_identifiers_must_be_supplied_manually(client):
    sign_in_as(client, "REGISTRY")
    payload = registry_payload()
    payload["receipt"].pop("tracking_number")

    response = client.post("/registry/intake", json=payload)

    assert response.status_code == 422


def test_help_form_fields_are_saved_separately_with_representative_identity(client):
    sign_in_as(client, "REGISTRY")
    payload = registry_payload()
    payload["receipt"].update({
        "filed_on_behalf": True,
        "authorization_received": True,
    })
    payload["help_form"] = {
        "schema_version": 1,
        "filer": {
            "name": {
                "surname": "Otieno",
                "first_name": "Kendi",
                "other_names": "A",
                "title": "Ms",
                "identification_type": "National ID",
                "identification_number": "ID-PRIVATE-123",
            },
            "postal_address": "P.O. Box 100",
            "physical_address": {
                "town": "Nairobi",
                "county": "Nairobi",
                "sub_county": "Westlands",
            },
            "contacts": {
                "mobile": "+254700000010",
                "office": None,
                "home": None,
                "email": "kendi@example.com",
            },
        },
        "represented_person": {
            "full_name": "Jane Client",
            "postal_address": "P.O. Box 200",
            "reason": "I am her appointed representative.",
            "authorized_to_act": True,
        },
        "respondent_advocate": {
            "name": {
                "surname": "Omondi",
                "first_name": "Peter",
                "other_names": None,
            },
            "firm_name": "Omondi & Co",
            "firm_size": "2-10",
            "postal_address": "P.O. Box 300",
            "postcode": "00100",
            "town": "Nairobi",
            "physical_address": {
                "building": "Co-op House",
                "street": "Haile Selassie Avenue",
                "town": "Nairobi",
            },
            "contacts": {
                "office": "+254200000001",
                "mobile": None,
                "email": "peter@example.invalid",
            },
        },
        "relationship_to_advocate": "CLIENT",
        "client_matter": {
            "first_contact_date": "2020-01-10",
            "last_contact_date": "2026-10-01",
            "complaint_raised_in_writing": True,
            "raised_with": "Senior partner",
            "correspondence_enclosed": True,
            "advocate_file_reference": "F-123",
            "fees_paid": True,
            "amount_paid": "25000",
            "receipts_issued": False,
            "taken_to_court_for_fees": "NO",
        },
        "new_advocate": {
            "name": {"surname": "Wanjiku", "first_name": "Njeri"},
            "firm_name": "New Firm",
            "date_instructed": "2026-11-01",
            "may_contact": False,
        },
        "work_details": {
            "work_description": "Represent the client in a land dispute.",
            "status": "The suit is pending.",
            "suit_filed": True,
            "suit_number": "ELC-123/2024",
            "court": "Environment and Land Court",
            "parties": "Jane v Doe",
            "stage": "Pre-trial",
            "court_documents": ["Pleading copy"],
        },
        "estate_details": {
            "deceased_name": "A. Client",
            "date_of_death": "2024-02-03",
            "administrators": "B. Executor",
            "is_beneficiary": True,
            "other_beneficiaries": "C. Beneficiary",
        },
        "road_accident_details": {
            "persons_injured_or_killed": "One passenger",
            "insured_or_defendant": "XYZ Ltd",
            "insurer": "ABC Insurance",
            "policy_number": "POL-1",
            "claim_number": "CLM-1",
            "settlement_amount": "100000",
            "amount_paid_to_beneficiary": "50000",
        },
        "complaint_description": "The advocate did not account for the client funds.",
        "requested_remedies": ["RETURN_FILE", "IMPROVE_COMMUNICATION"],
        "documents_requested_back": ["Original title copy"],
        "other_remedy_details": None,
        "declaration_date": "2027-01-01",
    }
    payload["complaint"].update({
        "complainant_name": "Jane Client",
        "complainant_email": None,
        "complainant_phone": None,
        "respondent_advocate": "Peter Omondi",
        "grounds": [],
        "summary": "The advocate did not account for the client funds.",
        "remedy_requested": "Return file; improve communication",
    })

    response = client.post("/registry/intake", json=payload)

    assert response.status_code == 201, response.text
    case_id = response.json()["id"]
    details = client.get(f"/cases/{case_id}/registry")
    assert details.status_code == 200
    assert details.json()["help_form"]["filer"]["name"]["first_name"] == "Kendi"
    assert details.json()["help_form"]["represented_person"]["full_name"] == "Jane Client"
    assert details.json()["help_form"]["road_accident_details"]["claim_number"] == "CLM-1"
    assert details.json()["help_form"]["requested_remedies"] == [
        "RETURN_FILE", "IMPROVE_COMMUNICATION",
    ]
    complaint = client.get(f"/complaints/{case_id}/details").json()
    assert complaint["complainant"]["name"] == "Jane Client"
    assert complaint["complainant"]["email"] is None
    assert complaint["complainant"]["phone"] is None
    audit = client.get(f"/cases/{case_id}").json()["audit"]
    assert "ID-PRIVATE-123" not in str(audit)
    events = client.get("/events", params={"case_id": case_id}).json()
    assert "ID-PRIVATE-123" not in str(events)


def test_help_form_migration_preserves_existing_complaints_and_allows_missing_contacts(tmp_path):
    database_path = tmp_path / "prior-registry.db"
    connection = sqlite3.connect(database_path)
    for version, statement in enumerate(MIGRATIONS[:-2], start=1):
        connection.executescript(statement)
        connection.execute(f"PRAGMA user_version = {version}")
    connection.execute(
        "INSERT INTO cases VALUES (?, ?, ?, ?, ?)",
        ("C-UPGRADE", "SUBMITTED", "[]", "[]", "{}"),
    )
    connection.execute(
        """INSERT INTO complaints
           (case_id, complainant_name, complainant_email, complainant_phone,
            respondent_advocate, respondent_firm, grounds_json, summary,
            remedy_requested, requested_amount, submitted_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        ("C-UPGRADE", "Jane", "jane@example.com", "0700000000",
         "Advocate One", "Firm One", "[]", "A sufficiently long complaint summary.",
         "Return documents", None, "2027-01-01T00:00:00+00:00"),
    )
    connection.commit()
    connection.close()

    upgraded = connect(str(database_path))
    try:
        row = upgraded.execute(
            "SELECT complainant_name, complainant_email, complainant_phone FROM complaints"
        ).fetchone()
        columns = {
            column["name"]: column["notnull"]
            for column in upgraded.execute("PRAGMA table_info(complaints)")
        }
        assert tuple(row) == ("Jane", "jane@example.com", "0700000000")
        assert columns["complainant_email"] == 0
        assert columns["complainant_phone"] == 0
        assert upgraded.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='registry_help_forms'"
        ).fetchone()
    finally:
        upgraded.close()
