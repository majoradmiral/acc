"""Jurisdiction screening decision — tests written before implementation."""
from __future__ import annotations

from datetime import datetime, timezone

from app.db import connect, load_case, save_case, transaction
from app.domain.state_machine import Case, Role, State

CHECKED = datetime(2026, 3, 1, 9, 0, tzinfo=timezone.utc)
GUARD = "jurisdiction_confirmed_by_human"


def _bare_case(case_id: str, database_path: str) -> None:
    connection = connect(database_path)
    try:
        with transaction(connection):
            save_case(connection, Case(case_id))
    finally:
        connection.close()


def _decision_body(**overrides) -> dict:
    body = {
        "outcome": "ACCEPTED",
        "rationale": "Respondent is on the roll and the complaint concerns client funds.",
        "checked_by": "officer-1",
        "checked_at": CHECKED.isoformat(),
        "checks": ["advocate_on_lsk_roll", "ground_within_ACC_mandate"],
        "referral_body": None,
        "actor_id": "officer-1",
        "actor_role": "REGISTRY",
    }
    body.update(overrides)
    return body


def _set_guard(client, case_id: str, guard: str, role: str = "REGISTRY") -> None:
    response = client.post(
        f"/cases/{case_id}/guards",
        json={"guard": guard, "actor_id": "officer-1", "actor_role": role},
    )
    assert response.status_code == 200, response.text


# --- Domain -----------------------------------------------------------------

def test_domain_validates_decision_and_returns_named_guard():
    from app.config import JURISDICTION_CHECKS, JURISDICTION_LEGAL_BASIS
    from app.domain.jurisdiction import (
        JurisdictionDecision,
        JurisdictionError,
        JurisdictionOutcome,
        decision_flags,
        validate_decision,
    )

    assert JURISDICTION_LEGAL_BASIS  # TO CONFIRM statutory label lives in config
    good = JurisdictionDecision(
        outcome=JurisdictionOutcome.ACCEPTED,
        rationale="Adequate screening note.",
        checked_by="officer-1",
        checked_at=CHECKED,
        checks=("advocate_on_lsk_roll",),
        referral_body=None,
    )
    validate_decision(good, allowed_checks=JURISDICTION_CHECKS)
    assert decision_flags(good) == {GUARD}

    bad_decisions = [
        JurisdictionDecision(JurisdictionOutcome.ACCEPTED, "  ", "officer-1",
                             CHECKED, ("advocate_on_lsk_roll",), None),
        JurisdictionDecision(JurisdictionOutcome.ACCEPTED, "Note", "  ",
                             CHECKED, ("advocate_on_lsk_roll",), None),
        JurisdictionDecision(JurisdictionOutcome.ACCEPTED, "Note", "officer-1",
                             CHECKED, (), None),
        JurisdictionDecision(JurisdictionOutcome.ACCEPTED, "Note", "officer-1",
                             CHECKED, ("made_up_check",), None),
        JurisdictionDecision(JurisdictionOutcome.ACCEPTED, "Note", "officer-1",
                             CHECKED, ("advocate_on_lsk_roll", "advocate_on_lsk_roll"), None),
        JurisdictionDecision(JurisdictionOutcome.REDIRECTED, "Note", "officer-1",
                             CHECKED, ("advocate_on_lsk_roll",), None),
        JurisdictionDecision(JurisdictionOutcome.ACCEPTED, "Note", "officer-1",
                             CHECKED, ("advocate_on_lsk_roll",), "Some other body"),
    ]
    for decision in bad_decisions:
        try:
            validate_decision(decision, allowed_checks=JURISDICTION_CHECKS)
        except JurisdictionError:
            continue
        raise AssertionError(f"invalid decision accepted: {decision}")


def test_jurisdiction_guard_allowlist_is_registry_only():
    from app.domain.guards import GuardError, validate_guard

    validate_guard(GUARD, Role.REGISTRY)
    for role in (Role.INVESTIGATOR, Role.COMPLAINANT, Role.SUPERADMIN):
        try:
            validate_guard(GUARD, role)
        except GuardError:
            continue
        raise AssertionError(f"wrong role accepted for jurisdiction guard: {role}")


# --- Named human guard and role enforcement ---------------------------------

def test_generic_guard_cannot_bypass_screening_decision(client, database_path):
    _bare_case("C-JUR-BYPASS", database_path)
    response = client.post(
        "/cases/C-JUR-BYPASS/guards",
        json={"guard": GUARD, "actor_id": "officer-1", "actor_role": "REGISTRY"},
    )
    assert response.status_code == 409, response.text
    assert "jurisdiction" in response.json()["detail"].lower()
    assert client.get("/cases/C-JUR-BYPASS/jurisdiction").json()["decision"] is None
    assert client.get("/cases/C-JUR-BYPASS").json()["flags"] == []


def test_decision_requires_registry_role(client, database_path):
    _bare_case("C-JUR-ROLE", database_path)
    denied = client.post(
        "/cases/C-JUR-ROLE/jurisdiction",
        json=_decision_body(actor_role="INVESTIGATOR"),
    )
    assert denied.status_code == 403, denied.text
    assert client.get("/cases/C-JUR-ROLE").json()["flags"] == []


def test_decision_requires_named_human_and_valid_checks(client, database_path):
    _bare_case("C-JUR-VALIDATE", database_path)
    blank_person = client.post(
        "/cases/C-JUR-VALIDATE/jurisdiction",
        json=_decision_body(checked_by="  "),
    )
    assert blank_person.status_code == 400
    unknown_check = client.post(
        "/cases/C-JUR-VALIDATE/jurisdiction",
        json=_decision_body(checks=["made_up_check"]),
    )
    assert unknown_check.status_code == 400
    assert client.get("/cases/C-JUR-VALIDATE").json()["flags"] == []


# --- Decision recording ------------------------------------------------------

def test_accepted_decision_records_audit_outbox_and_unlocks_registration(
    client, database_path
):
    _bare_case("C-JUR-OK", database_path)
    response = client.post("/cases/C-JUR-OK/jurisdiction", json=_decision_body())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["outcome"] == "ACCEPTED"
    assert GUARD in data["flags"]

    status = client.get("/cases/C-JUR-OK/jurisdiction").json()
    assert status["decision"]["checked_by"] == "officer-1"
    assert status["decision"]["legal_basis"]
    assert status["decision"]["checks"] == [
        "advocate_on_lsk_roll", "ground_within_ACC_mandate"
    ]

    case = client.get("/cases/C-JUR-OK").json()
    assert case["audit"][-1]["action"] == "jurisdiction_decision_recorded"
    assert case["audit"][-1]["details"]["outcome"] == "ACCEPTED"

    events = client.get("/events", params={"case_id": "C-JUR-OK"}).json()
    assert [event["event_type"] for event in events] == ["jurisdiction_accepted"]

    transition = client.post(
        "/cases/C-JUR-OK/transitions",
        json={"action": "register", "actor_id": "officer-1",
              "actor_role": "REGISTRY"},
    )
    assert transition.status_code == 200, transition.text
    assert transition.json()["state"] == State.REGISTERED.value

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-JUR-OK").verify_audit()
    finally:
        connection.close()


def test_referral_decision_emits_referral_event_and_unlocks_redirect(
    client, database_path
):
    _bare_case("C-JUR-REF", database_path)
    response = client.post(
        "/cases/C-JUR-REF/jurisdiction",
        json=_decision_body(
            outcome="REDIRECTED",
            referral_body="Law Society of Kenya",
            rationale="Respondent is not an advocate within the Commission's mandate.",
        ),
    )
    assert response.status_code == 200, response.text
    assert response.json()["outcome"] == "REDIRECTED"

    events = client.get("/events", params={"case_id": "C-JUR-REF"}).json()
    assert [event["event_type"] for event in events] == ["case_referred_out"]

    no_referral = client.post(
        "/cases/C-JUR-REF/jurisdiction",
        json=_decision_body(outcome="REDIRECTED", referral_body=None),
    )
    assert no_referral.status_code == 409

    transition = client.post(
        "/cases/C-JUR-REF/transitions",
        json={"action": "redirect", "actor_id": "officer-1",
              "actor_role": "REGISTRY"},
    )
    assert transition.status_code == 200, transition.text
    assert transition.json()["state"] == State.REDIRECTED.value


def test_screening_cannot_be_recorded_twice(client, database_path):
    _bare_case("C-JUR-DUP", database_path)
    assert client.post(
        "/cases/C-JUR-DUP/jurisdiction", json=_decision_body()
    ).status_code == 200
    duplicate = client.post("/cases/C-JUR-DUP/jurisdiction", json=_decision_body())
    assert duplicate.status_code == 409
    status = client.get("/cases/C-JUR-DUP/jurisdiction").json()
    assert len(status["decisions"]) == 1


def test_missing_case_returns_404(client):
    response = client.post(
        "/cases/C-JUR-MISSING/jurisdiction", json=_decision_body()
    )
    assert response.status_code == 404


def test_complaint_alias_route_records_the_same_decision(client, database_path):
    _bare_case("C-JUR-ALIAS", database_path)
    response = client.post(
        "/complaints/C-JUR-ALIAS/jurisdiction", json=_decision_body()
    )
    assert response.status_code == 200, response.text
    assert client.get("/complaints/C-JUR-ALIAS/jurisdiction").json()["decision"][
        "outcome"
    ] == "ACCEPTED"


def test_generic_guard_still_works_for_other_flags(client, database_path):
    _bare_case("C-JUR-OTHER", database_path)
    _set_guard(client, "C-JUR-OTHER", "notice_approved", "INVESTIGATOR")
    assert "notice_approved" in client.get("/cases/C-JUR-OTHER").json()["flags"]
