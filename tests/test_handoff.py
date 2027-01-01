from datetime import datetime, timedelta, timezone
import hashlib

from app.db import connect, load_case, save_case
from app.domain.state_machine import State


def sign_in_as(client, role):
    response = client.post("/auth/demo", json={"role": role})
    assert response.status_code == 200
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"


def create_registry_case(client):
    sign_in_as(client, "REGISTRY")
    response = client.post(
        "/registry/intake",
        json={
            "complaint": {
                "complainant_name": "Jane Client",
                "complainant_email": "jane@example.com",
                "complainant_phone": "+254700000009",
                "respondent_advocate": "Advocate Omondi",
                "respondent_firm": "Omondi & Co",
                "grounds": ["MISAPPROPRIATION_OR_NON_ACCOUNTING_OF_CLIENT_FUNDS"],
                "summary": "The advocate has not accounted for client funds.",
                "remedy_requested": "Account for and return the client funds",
            },
            "receipt": {
                "channel": "PHYSICAL",
                "received_at": "2027-01-01T10:00:00+03:00",
                "form_language": "ENGLISH",
                "form_signed": True,
                "filed_on_behalf": False,
                "authorization_received": None,
                "documents_received": [],
                "file_reference_number": "ACC/REG/001/2027",
                "tracking_number": "ACC/TRK/001/2027",
                "physical_docket_location": None,
            },
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def queue_for(response, division):
    return next(queue for queue in response.json()["queues"] if queue["division"] == division)


def test_handoff_waits_for_receiving_division_and_records_each_step(client):
    case_id = create_registry_case(client)

    request = client.post(
        f"/cases/{case_id}/handoffs",
        json={"to_division": "INVESTIGATOR", "reason": "Registry review is complete."},
    )
    assert request.status_code == 201, request.text
    handoff = request.json()
    assert handoff["status"] == "REQUESTED"

    sign_in_as(client, "SUPERADMIN")
    queues = client.get("/management/queues")
    assert queues.status_code == 200, queues.text
    registry_queue = queue_for(queues, "REGISTRY")
    source_case = next(
        case for case in registry_queue["cases"] if case["case_id"] == case_id
    )
    assert source_case["can_request_handoff"] is False
    investigator_queue = queue_for(queues, "INVESTIGATOR")
    assert any(item["id"] == handoff["id"] for item in investigator_queue["pending_handoffs"])

    sign_in_as(client, "INVESTIGATOR")
    accepted = client.post(
        f"/cases/{case_id}/handoffs/{handoff['id']}/accept",
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "ACCEPTED"

    sign_in_as(client, "SUPERADMIN")
    queues = client.get("/management/queues")
    assert queues.status_code == 200, queues.text
    assert any(
        case["case_id"] == case_id
        for case in queue_for(queues, "INVESTIGATOR")["cases"]
    )
    investigator_case = next(
        case for case in queue_for(queues, "INVESTIGATOR")["cases"]
        if case["case_id"] == case_id
    )
    assert investigator_case["officer"] == "demo:investigator"
    assert investigator_case["can_request_handoff"] is False
    assert not any(
        case["case_id"] == case_id
        for case in queue_for(queues, "REGISTRY")["cases"]
    )

    case = client.get(f"/cases/{case_id}").json()
    actions = [entry["action"] for entry in case["audit"]]
    assert actions[-2:] == ["handoff_requested", "handoff_accepted"]
    assert case["audit"][-1]["prev_hash"] == case["audit"][-2]["hash"]
    assert case["audit"][-2]["details"]["reason_sha256"] == hashlib.sha256(
        b"Registry review is complete."
    ).hexdigest()
    assert "Registry review is complete." not in str(case["audit"])
    events = client.get("/events", params={"case_id": case_id}).json()
    assert [event["event_type"] for event in events[-2:]] == [
        "handoff_requested",
        "handoff_accepted",
    ]
    assert "Registry review is complete." not in str(events)

    sign_in_as(client, "INVESTIGATOR")
    investigator_queue = client.get("/management/queues")
    assigned_case = next(
        case for case in investigator_queue.json()["queues"][0]["cases"]
        if case["case_id"] == case_id
    )
    assert assigned_case["can_request_handoff"] is True


def test_only_holding_and_receiving_divisions_can_act_on_handoff(client):
    case_id = create_registry_case(client)

    sign_in_as(client, "INVESTIGATOR")
    request = client.post(
        f"/cases/{case_id}/handoffs",
        json={"to_division": "ADR_OFFICER", "reason": "Request from wrong division."},
    )
    assert request.status_code == 403

    sign_in_as(client, "SUPERADMIN")
    admin_request = client.post(
        f"/cases/{case_id}/handoffs",
        json={"to_division": "INVESTIGATOR", "reason": "Admin bypass is not allowed."},
    )
    assert admin_request.status_code == 403

    sign_in_as(client, "REGISTRY")
    request = client.post(
        f"/cases/{case_id}/handoffs",
        json={"to_division": "INVESTIGATOR", "reason": "Send for investigation."},
    )
    assert request.status_code == 201, request.text
    handoff_id = request.json()["id"]

    wrong_receiver = client.post(
        f"/cases/{case_id}/handoffs/{handoff_id}/accept",
    )
    assert wrong_receiver.status_code == 403
    sign_in_as(client, "ADR_OFFICER")
    wrong_division_history = client.get(f"/cases/{case_id}/handoffs")
    assert wrong_division_history.status_code == 403

    sign_in_as(client, "INVESTIGATOR")
    accepted = client.post(
        f"/cases/{case_id}/handoffs/{handoff_id}/accept",
    )
    assert accepted.status_code == 200


def test_rejected_handoff_keeps_case_with_source_division(client):
    case_id = create_registry_case(client)
    request = client.post(
        f"/cases/{case_id}/handoffs",
        json={"to_division": "INVESTIGATOR", "reason": "Send for investigation."},
    )
    assert request.status_code == 201, request.text
    handoff_id = request.json()["id"]

    sign_in_as(client, "INVESTIGATOR")
    rejected = client.post(
        f"/cases/{case_id}/handoffs/{handoff_id}/reject",
        json={"reason": "The referral is missing required documents."},
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "REJECTED"

    audit = client.get(f"/cases/{case_id}").json()["audit"]
    assert audit[-1]["details"]["rejection_reason_sha256"] == hashlib.sha256(
        b"The referral is missing required documents."
    ).hexdigest()

    sign_in_as(client, "SUPERADMIN")
    queues = client.get("/management/queues")
    assert queues.status_code == 200, queues.text
    assert any(
        case["case_id"] == case_id
        for case in queue_for(queues, "REGISTRY")["cases"]
    )
    assert not queue_for(queues, "INVESTIGATOR")["pending_handoffs"]


def test_case_cannot_have_multiple_pending_handoffs_and_rejection_needs_reason(client):
    case_id = create_registry_case(client)
    request = client.post(
        f"/cases/{case_id}/handoffs",
        json={"to_division": "INVESTIGATOR", "reason": "Send for investigation."},
    )
    assert request.status_code == 201, request.text
    handoff_id = request.json()["id"]

    duplicate = client.post(
        f"/cases/{case_id}/handoffs",
        json={"to_division": "ADR_OFFICER", "reason": "Send for ADR."},
    )
    assert duplicate.status_code == 409

    sign_in_as(client, "INVESTIGATOR")
    missing_reason = client.post(
        f"/cases/{case_id}/handoffs/{handoff_id}/reject",
        json={"reason": "  "},
    )
    assert missing_reason.status_code == 400

    accepted = client.post(f"/cases/{case_id}/handoffs/{handoff_id}/accept")
    assert accepted.status_code == 200
    repeated = client.post(f"/cases/{case_id}/handoffs/{handoff_id}/accept")
    assert repeated.status_code == 409


def test_division_queue_is_scoped_and_marks_overdue_deadlines(client, database_path):
    case_id = create_registry_case(client)
    connection = connect(database_path)
    case = load_case(connection, case_id)
    case.deadlines["test_deadline"] = datetime.now(timezone.utc) - timedelta(days=1)
    save_case(connection, case)
    connection.close()

    sign_in_as(client, "REGISTRY")
    queues = client.get("/management/queues")
    assert queues.status_code == 200, queues.text
    assert [queue["division"] for queue in queues.json()["queues"]] == ["REGISTRY"]
    assigned_case = next(
        case for case in queues.json()["queues"][0]["cases"]
        if case["case_id"] == case_id
    )
    assert assigned_case["overdue"] is True
    assert assigned_case["overdue_deadlines"] == ["test_deadline"]


def test_inactive_workflow_deadlines_are_not_reported_as_overdue(client, database_path):
    case_id = create_registry_case(client)
    connection = connect(database_path)
    case = load_case(connection, case_id)
    case.state = State.UNDER_INVESTIGATION
    case.deadlines["advocate_response"] = (
        datetime.now(timezone.utc) - timedelta(days=1)
    )
    save_case(connection, case)
    connection.close()

    sign_in_as(client, "REGISTRY")
    queues = client.get("/management/queues")
    assigned_case = next(
        case for case in queues.json()["queues"][0]["cases"]
        if case["case_id"] == case_id
    )
    assert assigned_case["overdue"] is False
    assert assigned_case["overdue_deadlines"] == []


def test_only_superadmin_can_view_all_division_queues(client):
    sign_in_as(client, "COMPLAINANT")
    response = client.get("/management/queues")
    assert response.status_code == 403

    sign_in_as(client, "SUPERADMIN")
    response = client.get("/management/queues")
    assert response.status_code == 200, response.text
    assert [queue["division"] for queue in response.json()["queues"]] == [
        "REGISTRY",
        "INVESTIGATOR",
        "ADR_OFFICER",
        "PROSECUTOR",
        "TRIBUNAL",
        "ENFORCEMENT",
    ]
