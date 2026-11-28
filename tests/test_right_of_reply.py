"""Right of reply to notice — tests written before implementation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.db import connect, load_case, save_case, transaction
from app.domain.state_machine import Case, Role, State


SERVED = datetime(2026, 3, 1, 9, 0, tzinfo=timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _notice_case(case_id: str, database_path: str) -> None:
    """Put a bare case into NOTICE_ISSUED without touching seeded cases."""
    connection = connect(database_path)
    try:
        with transaction(connection):
            save_case(connection, Case(case_id, state=State.NOTICE_ISSUED))
    finally:
        connection.close()


def _set_guard(client, case_id: str, guard: str, role: str = "INVESTIGATOR") -> None:
    response = client.post(
        f"/cases/{case_id}/guards",
        json={"guard": guard, "actor_id": "officer-1", "actor_role": role},
    )
    assert response.status_code == 200, response.text


# --- Domain -----------------------------------------------------------------

def test_response_due_date_runs_from_service_not_notice_issue():
    from app.config import NOTICE_RESPONSE_DAYS
    from app.domain.right_of_reply import response_due_date

    assert NOTICE_RESPONSE_DAYS == 14  # to confirm
    assert response_due_date(SERVED, NOTICE_RESPONSE_DAYS) == SERVED + timedelta(days=14)


def test_audit_helper_keeps_state_machine_hash_chain():
    from app.domain.audit import append_audit_event

    case = Case("C-AUDIT")
    entry = append_audit_event(
        case,
        action="notice_service_recorded",
        actor_id="officer-1",
        actor_role="REGISTRY",
    )
    payload = {key: value for key, value in entry.items() if key != "hash"}
    assert entry["hash"] == Case._hash(payload)
    assert case.verify_audit()


def test_guard_allowlist_rejects_unknown_and_wrong_role():
    from app.domain.guards import GuardError, validate_guard

    validate_guard("notice_service_confirmed_by_human", Role.REGISTRY)
    try:
        validate_guard("made_up_guard", Role.SUPERADMIN)
    except GuardError:
        pass
    else:
        raise AssertionError("unknown guard was accepted")
    try:
        validate_guard("advocate_reply_reviewed_by_human", Role.COMPLAINANT)
    except GuardError:
        pass
    else:
        raise AssertionError("wrong role was accepted")


# --- Named human guards ------------------------------------------------------

def test_generic_guard_endpoint_requires_allowed_role(client, database_path):
    _notice_case("C-GUARD", database_path)
    denied = client.post(
        "/cases/C-GUARD/guards",
        json={
            "guard": "notice_service_confirmed_by_human",
            "actor_id": "citizen-1",
            "actor_role": "COMPLAINANT",
        },
    )
    assert denied.status_code == 403
    _set_guard(client, "C-GUARD", "notice_service_confirmed_by_human", "REGISTRY")
    case = client.get("/cases/C-GUARD").json()
    assert "notice_service_confirmed_by_human" in case["flags"]


# --- Service of notice -------------------------------------------------------

def test_notice_service_requires_guard_and_role(client, database_path):
    _notice_case("C-SVC-NOGUARD", database_path)
    body = {
        "served_at": _iso(SERVED),
        "served_by": "registry-1",
        "method": "EMAIL",
        "proof_reference": "PROOF-1",
        "actor_id": "officer-1",
        "actor_role": "INVESTIGATOR",
    }
    assert client.post("/cases/C-SVC-NOGUARD/notice/service", json=body).status_code == 409

    _set_guard(client, "C-SVC-NOGUARD", "notice_service_confirmed_by_human")
    wrong_role = {**body, "actor_role": "COMPLAINANT"}
    assert client.post(
        "/cases/C-SVC-NOGUARD/notice/service", json=wrong_role
    ).status_code == 403


def test_notice_service_writes_due_date_audit_and_outbox(client, database_path):
    _notice_case("C-SVC-OK", database_path)
    _set_guard(client, "C-SVC-OK", "notice_service_confirmed_by_human")
    response = client.post(
        "/cases/C-SVC-OK/notice/service",
        json={
            "served_at": _iso(SERVED),
            "served_by": "registry-1",
            "method": "EMAIL",
            "proof_reference": "PROOF-1",
            "actor_id": "officer-1",
            "actor_role": "INVESTIGATOR",
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "AWAITING_REPLY"
    assert data["due_at"] == _iso(SERVED + timedelta(days=14))

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-SVC-OK").verify_audit()
    finally:
        connection.close()
    case = client.get("/cases/C-SVC-OK").json()
    assert case["audit"][-1]["action"] == "notice_service_recorded"
    assert "advocate_response" not in case["deadlines"]

    events = client.get("/events", params={"case_id": "C-SVC-OK"}).json()
    assert [event["event_type"] for event in events] == ["notice_served"]


# --- Advocate reply ----------------------------------------------------------

def test_advocate_reply_is_recorded_with_advocate_actor(client, database_path):
    _notice_case("C-REPLY", database_path)
    _set_guard(client, "C-REPLY", "notice_service_confirmed_by_human")
    client.post(
        "/cases/C-REPLY/notice/service",
        json={
            "served_at": _iso(SERVED),
            "served_by": "registry-1",
            "method": "EMAIL",
            "proof_reference": "PROOF-1",
            "actor_id": "officer-1",
            "actor_role": "INVESTIGATOR",
        },
    )
    response = client.post(
        "/cases/C-REPLY/reply",
        json={
            "advocate_id": "ADV-1",
            "advocate_name": "Advocate One",
            "received_at": _iso(SERVED + timedelta(days=3)),
            "summary": "The funds were remitted in two instalments.",
            "document_reference": "REPLY-PDF-1",
            "actor_id": "officer-1",
            "actor_role": "INVESTIGATOR",
        },
    )
    assert response.status_code == 200, response.text
    status = client.get("/cases/C-REPLY/reply").json()
    assert status["status"] == "REPLY_RECEIVED"
    assert status["reply"]["actor"]["kind"] == "ADVOCATE"
    assert status["reply"]["advocate_id"] == "ADV-1"
    assert client.get("/cases/C-REPLY").json()["audit"][-1]["action"] == "advocate_reply_recorded"
    events = client.get("/events", params={"case_id": "C-REPLY"}).json()
    assert [event["event_type"] for event in events] == [
        "notice_served", "advocate_reply_recorded"
    ]


# --- Extension ---------------------------------------------------------------

def test_extension_requires_named_guard_and_future_date(client, database_path):
    _notice_case("C-EXT", database_path)
    _set_guard(client, "C-EXT", "notice_service_confirmed_by_human")
    client.post(
        "/cases/C-EXT/notice/service",
        json={
            "served_at": _iso(SERVED),
            "served_by": "registry-1",
            "method": "EMAIL",
            "proof_reference": "PROOF-1",
            "actor_id": "officer-1",
            "actor_role": "INVESTIGATOR",
        },
    )
    body = {
        "extended_to": _iso(SERVED + timedelta(days=21)),
        "reason": "Advocate requested time to locate bank records.",
        "actor_id": "officer-1",
        "actor_role": "INVESTIGATOR",
    }
    assert client.post("/cases/C-EXT/reply/extension", json=body).status_code == 409

    _set_guard(client, "C-EXT", "reply_extension_approved_by_human")
    bad = {**body, "extended_to": _iso(SERVED)}
    assert client.post("/cases/C-EXT/reply/extension", json=bad).status_code == 400

    response = client.post("/cases/C-EXT/reply/extension", json=body)
    assert response.status_code == 200, response.text
    status = client.get("/cases/C-EXT/reply").json()
    assert status["status"] == "EXTENDED"
    assert status["due_at"] == body["extended_to"]
    assert status["extension_count"] == 1


# --- Review and investigation handoff ---------------------------------------

def test_review_unlocks_begin_investigation(client, database_path):
    _notice_case("C-REVIEW", database_path)
    _set_guard(client, "C-REVIEW", "notice_service_confirmed_by_human")
    client.post(
        "/cases/C-REVIEW/notice/service",
        json={
            "served_at": _iso(SERVED),
            "served_by": "registry-1",
            "method": "EMAIL",
            "proof_reference": "PROOF-1",
            "actor_id": "officer-1",
            "actor_role": "INVESTIGATOR",
        },
    )
    client.post(
        "/cases/C-REVIEW/reply",
        json={
            "advocate_id": "ADV-1",
            "advocate_name": "Advocate One",
            "received_at": _iso(SERVED + timedelta(days=3)),
            "summary": "The funds were remitted in two instalments.",
            "document_reference": "REPLY-PDF-1",
            "actor_id": "officer-1",
            "actor_role": "INVESTIGATOR",
        },
    )
    blocked = client.post(
        "/cases/C-REVIEW/transitions",
        json={"action": "begin_investigation", "actor_id": "officer-1",
              "actor_role": "INVESTIGATOR"},
    )
    assert blocked.status_code == 409

    _set_guard(client, "C-REVIEW", "advocate_reply_reviewed_by_human")
    reviewed = client.post(
        "/cases/C-REVIEW/reply/review",
        json={
            "reviewed_at": _iso(SERVED + timedelta(days=5)),
            "reviewed_by": "officer-2",
            "notes": "Reply noted; investigator to verify the bank records.",
            "actor_id": "officer-2",
            "actor_role": "INVESTIGATOR",
        },
    )
    assert reviewed.status_code == 200, reviewed.text
    allowed = client.post(
        "/cases/C-REVIEW/transitions",
        json={"action": "begin_investigation", "actor_id": "officer-1",
              "actor_role": "INVESTIGATOR"},
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["state"] == State.UNDER_INVESTIGATION.value

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-REVIEW").verify_audit()
    finally:
        connection.close()
    events = client.get("/events", params={"case_id": "C-REVIEW"}).json()
    assert [event["event_type"] for event in events] == [
        "notice_served", "advocate_reply_recorded", "advocate_reply_reviewed"
    ]


def test_advocate_is_not_added_to_role_enum():
    assert not hasattr(Role, "ADVOCATE")
