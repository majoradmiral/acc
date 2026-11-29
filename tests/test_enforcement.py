"""Enforcement, recovery and contempt referral — tests written before implementation."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.db import connect, load_case, save_case, transaction
from app.domain.state_machine import Case, State

RECOVERED = datetime(2026, 6, 1, 9, 0, tzinfo=timezone.utc)
CONTEMPT_GUARD = "contempt_referral_approved_by_human"


def _case(case_id: str, database_path: str, state: State = State.APPEAL_WINDOW) -> None:
    connection = connect(database_path)
    try:
        with transaction(connection):
            save_case(connection, Case(case_id, state=state))
    finally:
        connection.close()


def _set_guard(client, case_id: str, guard: str, role: str) -> None:
    response = client.post(
        f"/cases/{case_id}/guards",
        json={"guard": guard, "actor_id": "officer-1", "actor_role": role},
    )
    assert response.status_code == 200, response.text


def _recovery_body(**overrides) -> dict:
    body = {
        "action": "DEMAND",
        "amount_recovered": "20000",
        "recovered_at": RECOVERED.isoformat(),
        "reference": "PAYMENT-REF-1",
        "recorded_by": "enf-1",
        "actor_id": "enf-1",
        "actor_role": "ENFORCEMENT",
    }
    body.update(overrides)
    return body


def _referral_body(**overrides) -> dict:
    body = {
        "grounds": "The advocate willfully refused to comply with the surrender order.",
        "referred_to": "High Court",
        "referred_at": RECOVERED.isoformat(),
        "approved_by": "officer-2",
        "evidence_refs": ["EV-1"],
        "actor_id": "enf-1",
        "actor_role": "ENFORCEMENT",
    }
    body.update(overrides)
    return body


# --- Domain -----------------------------------------------------------------

def test_domain_satisfaction_and_validation():
    from app.config import ENFORCEMENT_ACTIONS
    from app.domain.enforcement import (
        ContemptReferral,
        EnforcementError,
        RecoveryRecord,
        satisfaction_status,
        validate_referral,
        validate_recovery,
    )

    assert ENFORCEMENT_ACTIONS["DEMAND"]
    assert satisfaction_status(Decimal("50000"), Decimal("0")).value == "UNSATISFIED"
    assert satisfaction_status(Decimal("50000"), Decimal("20000")).value == "PARTIAL"
    assert satisfaction_status(Decimal("50000"), Decimal("50000")).value == "SATISFIED"

    good = RecoveryRecord("DEMAND", Decimal("20000"), RECOVERED, "REF-1", "enf-1")
    validate_recovery(good, allowed_actions=ENFORCEMENT_ACTIONS)
    referral = ContemptReferral("Detailed grounds for the referral.",
                                "High Court", RECOVERED, "officer-2", ("EV-1",))
    validate_referral(referral)

    for bad in (
        RecoveryRecord("MADE_UP", Decimal("1"), RECOVERED, "REF-1", "enf-1"),
        RecoveryRecord("DEMAND", Decimal("-1"), RECOVERED, "REF-1", "enf-1"),
        RecoveryRecord("DEMAND", Decimal("1"), RECOVERED, "  ", "enf-1"),
        RecoveryRecord("DEMAND", Decimal("1"), RECOVERED, "REF-1", "  "),
    ):
        try:
            validate_recovery(bad, allowed_actions=ENFORCEMENT_ACTIONS)
        except EnforcementError:
            continue
        raise AssertionError(f"invalid recovery accepted: {bad}")

    for bad in (
        ContemptReferral("  ", "High Court", RECOVERED, "officer-2", ("EV-1",)),
        ContemptReferral("Detailed grounds for the referral.", "  ",
                         RECOVERED, "officer-2", ("EV-1",)),
        ContemptReferral("Detailed grounds for the referral.", "High Court",
                         RECOVERED, "  ", ("EV-1",)),
        ContemptReferral("Detailed grounds for the referral.", "High Court",
                         RECOVERED, "officer-2", ()),
    ):
        try:
            validate_referral(bad)
        except EnforcementError:
            continue
        raise AssertionError(f"invalid referral accepted: {bad}")


def test_contempt_guard_is_named_and_role_limited():
    from app.domain.guards import GuardError, validate_guard
    from app.domain.state_machine import Role

    validate_guard(CONTEMPT_GUARD, Role.ENFORCEMENT)
    validate_guard(CONTEMPT_GUARD, Role.PROSECUTOR)
    for role in (Role.COMPLAINANT, Role.INVESTIGATOR):
        try:
            validate_guard(CONTEMPT_GUARD, role)
        except GuardError:
            continue
        raise AssertionError(f"wrong role accepted for contempt guard: {role}")


# --- Recovery ----------------------------------------------------------------

def test_recovery_requires_role_and_post_appeal_state(client, database_path):
    _case("C-ENF-ROLE", database_path)
    denied = client.post(
        "/cases/C-ENF-ROLE/enforcement/recovery",
        json=_recovery_body(actor_role="COMPLAINANT"),
    )
    assert denied.status_code == 403, denied.text

    _case("C-ENF-STATE", database_path, state=State.SUBMITTED)
    blocked = client.post(
        "/cases/C-ENF-STATE/enforcement/recovery", json=_recovery_body()
    )
    assert blocked.status_code == 409


def test_recovery_validates_action_and_amount(client, database_path):
    _case("C-ENF-VALIDATE", database_path)
    bad = client.post(
        "/cases/C-ENF-VALIDATE/enforcement/recovery",
        json=_recovery_body(action="MADE_UP"),
    )
    assert bad.status_code == 400
    negative = client.post(
        "/cases/C-ENF-VALIDATE/enforcement/recovery",
        json=_recovery_body(amount_recovered="-1"),
    )
    assert negative.status_code == 400


def test_recovery_writes_audit_and_outbox(client, database_path):
    _case("C-ENF-OK", database_path)
    response = client.post(
        "/cases/C-ENF-OK/enforcement/recovery", json=_recovery_body()
    )
    assert response.status_code == 200, response.text
    assert response.json()["amount_recovered"] == "20000"

    status = client.get("/cases/C-ENF-OK/enforcement").json()
    assert len(status["records"]) == 1
    assert status["total_recovered"] == "20000"

    case = client.get("/cases/C-ENF-OK").json()
    assert case["audit"][-1]["action"] == "recovery_recorded"
    events = client.get("/events", params={"case_id": "C-ENF-OK"}).json()
    assert [event["event_type"] for event in events] == ["recovery_recorded"]

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-ENF-OK").verify_audit()
    finally:
        connection.close()


def test_satisfaction_progresses_to_satisfied(client, database_path):
    connection = connect(database_path)
    try:
        with transaction(connection):
            case = Case("C-ENF-SAT", state=State.DETERMINED)
            case.flags.add("ruling_signed")
            save_case(connection, case)
    finally:
        connection.close()

    sanction = client.post(
        "/cases/C-ENF-SAT/sanctions",
        json={
            "kind": "FINE",
            "summary": "A fine is imposed for the unexplained client funds shortfall.",
            "amount": "50000",
            "imposed_by": "tribunal-1",
            "imposed_at": RECOVERED.isoformat(),
            "ruling_reference": "RULING-SAT-1",
            "actor_id": "tribunal-1",
            "actor_role": "TRIBUNAL",
        },
    )
    assert sanction.status_code == 200, sanction.text
    opened = client.post(
        "/cases/C-ENF-SAT/transitions",
        json={"action": "open_appeal_window", "actor_id": "enf-1",
              "actor_role": "ENFORCEMENT"},
    )
    assert opened.status_code == 200, opened.text

    assert client.post(
        "/cases/C-ENF-SAT/enforcement/recovery", json=_recovery_body()
    ).status_code == 200
    status = client.get("/cases/C-ENF-SAT/enforcement").json()
    assert status["total_ordered"] == "50000"
    assert status["satisfaction"] == "PARTIAL"

    assert client.post(
        "/cases/C-ENF-SAT/enforcement/recovery",
        json=_recovery_body(amount_recovered="30000", reference="PAYMENT-REF-2"),
    ).status_code == 200
    status = client.get("/cases/C-ENF-SAT/enforcement").json()
    assert status["total_recovered"] == "50000"
    assert status["satisfaction"] == "SATISFIED"


# --- Contempt referral -------------------------------------------------------

def test_contempt_referral_requires_named_guard_and_role(client, database_path):
    _case("C-ENF-CONT", database_path)
    no_guard = client.post(
        "/cases/C-ENF-CONT/enforcement/contempt", json=_referral_body()
    )
    assert no_guard.status_code == 409
    assert CONTEMPT_GUARD in no_guard.json()["detail"]

    _set_guard(client, "C-ENF-CONT", CONTEMPT_GUARD, "ENFORCEMENT")
    wrong_role = client.post(
        "/cases/C-ENF-CONT/enforcement/contempt",
        json=_referral_body(actor_role="COMPLAINANT"),
    )
    assert wrong_role.status_code == 403

    response = client.post(
        "/cases/C-ENF-CONT/enforcement/contempt", json=_referral_body()
    )
    assert response.status_code == 200, response.text
    case = client.get("/cases/C-ENF-CONT").json()
    assert case["audit"][-1]["action"] == "contempt_referral_made"
    events = client.get("/events", params={"case_id": "C-ENF-CONT"}).json()
    assert [event["event_type"] for event in events] == ["contempt_referral_made"]


def test_generic_close_transition_requires_enforcement_record(client, database_path):
    _case("C-ENF-CLOSE", database_path)
    blocked = client.post(
        "/cases/C-ENF-CLOSE/transitions",
        json={"action": "close", "actor_id": "enf-1", "actor_role": "ENFORCEMENT"},
    )
    assert blocked.status_code == 409
    assert "enforcement" in blocked.json()["detail"].lower()

    assert client.post(
        "/cases/C-ENF-CLOSE/enforcement/recovery", json=_recovery_body()
    ).status_code == 200
    allowed = client.post(
        "/cases/C-ENF-CLOSE/transitions",
        json={"action": "close", "actor_id": "enf-1", "actor_role": "ENFORCEMENT"},
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["state"] == State.CLOSED.value


def test_missing_case_returns_404(client):
    response = client.post(
        "/cases/C-ENF-MISSING/enforcement/recovery", json=_recovery_body()
    )
    assert response.status_code == 404
