"""14-day appeal: filing, stay and outcome — tests written before implementation."""
from __future__ import annotations

from datetime import datetime, timezone

from app.db import connect, load_case, save_case, transaction
from app.domain.state_machine import Case, State

DEADLINE = datetime(2026, 6, 15, 9, 0, tzinfo=timezone.utc)
FILED = datetime(2026, 6, 10, 9, 0, tzinfo=timezone.utc)
LATE = datetime(2026, 6, 16, 9, 0, tzinfo=timezone.utc)
STAY_GUARD = "appeal_stay_approved_by_human"
OUTCOME_GUARD = "appeal_outcome_recorded_by_human"


def _case(case_id, database_path, state=State.APPEAL_WINDOW, deadline=DEADLINE):
    connection = connect(database_path)
    try:
        with transaction(connection):
            case = Case(case_id, state=state)
            if deadline is not None:
                case.deadlines["appeal_deadline"] = deadline
            save_case(connection, case)
    finally:
        connection.close()


def _set_guard(client, case_id: str, guard: str, role: str = "TRIBUNAL") -> None:
    response = client.post(
        f"/cases/{case_id}/guards",
        json={"guard": guard, "actor_id": "officer-1", "actor_role": role},
    )
    assert response.status_code == 200, response.text


def _filing_body(**overrides) -> dict:
    body = {
        "filed_by": "advocate-1",
        "filed_by_kind": "ADVOCATE",
        "filed_at": FILED.isoformat(),
        "grounds": "The tribunal misapplied the statutory ceiling on compensation.",
        "case_number": "APPEAL-2026-01",
        "actor_id": "registry-1",
        "actor_role": "REGISTRY",
    }
    body.update(overrides)
    return body


def _stay_body(**overrides) -> dict:
    body = {
        "approved_by": "tribunal-1",
        "approved_at": FILED.isoformat(),
        "conditions": "The advocate must deposit the fine pending the appeal.",
        "order_reference": "STAY-ORDER-1",
        "actor_id": "tribunal-1",
        "actor_role": "TRIBUNAL",
    }
    body.update(overrides)
    return body


def _outcome_body(**overrides) -> dict:
    body = {
        "outcome": "UPHELD",
        "decided_by": "tribunal-1",
        "decided_at": FILED.isoformat(),
        "ruling_reference": "APPEAL-RULING-1",
        "summary": "The appeal is upheld and the sanction stands as recorded.",
        "actor_id": "tribunal-1",
        "actor_role": "TRIBUNAL",
    }
    body.update(overrides)
    return body


# --- Domain -----------------------------------------------------------------

def test_domain_validates_appeal_records():
    from app.config import APPEAL_ACTOR_KINDS, APPEAL_OUTCOMES, APPEAL_PERIOD_DAYS
    from app.domain.appeal import (
        AppealError,
        AppealFiling,
        AppealOutcome,
        StayOfExecution,
        is_timely,
        validate_filing,
        validate_outcome,
        validate_stay,
    )

    assert APPEAL_PERIOD_DAYS == 14  # TO CONFIRM in config
    assert APPEAL_OUTCOMES["UPHELD"] and APPEAL_ACTOR_KINDS

    assert is_timely(FILED, DEADLINE) is True
    assert is_timely(DEADLINE, DEADLINE) is True
    assert is_timely(LATE, DEADLINE) is False

    good_filing = AppealFiling("advocate-1", "ADVOCATE", FILED,
                               "Detailed grounds of appeal with reasons.", "A-1")
    validate_filing(good_filing, allowed_kinds=APPEAL_ACTOR_KINDS)
    good_stay = StayOfExecution("tribunal-1", FILED,
                                "Detailed conditions for the stay order.", "SO-1")
    validate_stay(good_stay)
    good_outcome = AppealOutcome("UPHELD", "tribunal-1", FILED, "R-1",
                                 "Detailed summary of the appeal ruling.")
    validate_outcome(good_outcome, allowed_outcomes=APPEAL_OUTCOMES)

    for bad in (
        AppealFiling("  ", "ADVOCATE", FILED, "Detailed grounds of appeal.", "A-1"),
        AppealFiling("advocate-1", "MADE_UP", FILED, "Detailed grounds of appeal.", "A-1"),
        AppealFiling("advocate-1", "ADVOCATE", FILED, "  ", "A-1"),
        AppealFiling("advocate-1", "ADVOCATE", FILED,
                     "Detailed grounds of appeal.", "  "),
    ):
        try:
            validate_filing(bad, allowed_kinds=APPEAL_ACTOR_KINDS)
        except AppealError:
            continue
        raise AssertionError(f"invalid filing accepted: {bad}")

    for bad in (
        StayOfExecution("  ", FILED, "Detailed conditions for the stay order.", "SO-1"),
        StayOfExecution("tribunal-1", FILED, "  ", "SO-1"),
        StayOfExecution("tribunal-1", FILED, "Detailed conditions for the stay order.", "  "),
    ):
        try:
            validate_stay(bad)
        except AppealError:
            continue
        raise AssertionError(f"invalid stay accepted: {bad}")

    for bad in (
        AppealOutcome("MADE_UP", "tribunal-1", FILED, "R-1", "Detailed appeal ruling."),
        AppealOutcome("UPHELD", "  ", FILED, "R-1", "Detailed appeal ruling."),
        AppealOutcome("UPHELD", "tribunal-1", FILED, "  ", "Detailed appeal ruling."),
        AppealOutcome("UPHELD", "tribunal-1", FILED, "R-1", "  "),
    ):
        try:
            validate_outcome(bad, allowed_outcomes=APPEAL_OUTCOMES)
        except AppealError:
            continue
        raise AssertionError(f"invalid outcome accepted: {bad}")


def test_appeal_guards_are_named_and_tribunal_only():
    from app.domain.guards import GuardError, validate_guard
    from app.domain.state_machine import Role

    validate_guard(STAY_GUARD, Role.TRIBUNAL)
    validate_guard(OUTCOME_GUARD, Role.TRIBUNAL)
    for guard in (STAY_GUARD, OUTCOME_GUARD):
        for role in (Role.COMPLAINANT, Role.INVESTIGATOR, Role.REGISTRY):
            try:
                validate_guard(guard, role)
            except GuardError:
                continue
            raise AssertionError(f"wrong role accepted for {guard}: {role}")


# --- Filing -----------------------------------------------------------------

def test_filing_requires_state_role_and_timeliness(client, database_path):
    _case("C-APP-ROLE", database_path)
    denied = client.post(
        "/cases/C-APP-ROLE/appeal/filing",
        json=_filing_body(actor_role="COMPLAINANT"),
    )
    assert denied.status_code == 403, denied.text

    _case("C-APP-STATE", database_path, state=State.SUBMITTED)
    blocked = client.post(
        "/cases/C-APP-STATE/appeal/filing", json=_filing_body()
    )
    assert blocked.status_code == 409

    _case("C-APP-LATE", database_path)
    late = client.post(
        "/cases/C-APP-LATE/appeal/filing", json=_filing_body(filed_at=LATE.isoformat())
    )
    assert late.status_code == 409
    assert "14" in late.json()["detail"] or "deadline" in late.json()["detail"].lower()


def test_filing_validates_fields(client, database_path):
    _case("C-APP-VALIDATE", database_path)
    bad = client.post(
        "/cases/C-APP-VALIDATE/appeal/filing",
        json=_filing_body(filed_by_kind="MADE_UP"),
    )
    assert bad.status_code == 400
    assert client.get("/cases/C-APP-VALIDATE/appeal").json()["filing"] is None


def test_filing_writes_audit_outbox_and_blocks_duplicates(client, database_path):
    _case("C-APP-OK", database_path)
    response = client.post("/cases/C-APP-OK/appeal/filing", json=_filing_body())
    assert response.status_code == 200, response.text
    assert response.json()["timely"] is True

    status = client.get("/cases/C-APP-OK/appeal").json()
    assert status["filing"]["case_number"] == "APPEAL-2026-01"
    assert status["appeal_period_days"] == 14
    assert status["stay"] is None and status["outcome"] is None

    case = client.get("/cases/C-APP-OK").json()
    assert case["audit"][-1]["action"] == "appeal_filed"
    events = client.get("/events", params={"case_id": "C-APP-OK"}).json()
    assert [event["event_type"] for event in events] == ["appeal_filed"]

    duplicate = client.post("/cases/C-APP-OK/appeal/filing", json=_filing_body())
    assert duplicate.status_code == 409

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-APP-OK").verify_audit()
    finally:
        connection.close()


# --- Stay -------------------------------------------------------------------

def test_stay_requires_named_guard_role_and_audit(client, database_path):
    _case("C-APP-STAY", database_path)
    no_guard = client.post(
        "/cases/C-APP-STAY/appeal/stay", json=_stay_body()
    )
    assert no_guard.status_code == 409
    assert STAY_GUARD in no_guard.json()["detail"]

    _set_guard(client, "C-APP-STAY", STAY_GUARD)
    wrong_role = client.post(
        "/cases/C-APP-STAY/appeal/stay",
        json=_stay_body(actor_role="ENFORCEMENT"),
    )
    assert wrong_role.status_code == 403

    valid = client.post("/cases/C-APP-STAY/appeal/stay", json=_stay_body())
    assert valid.status_code == 200, valid.text
    status = client.get("/cases/C-APP-STAY/appeal").json()
    assert status["stay"]["order_reference"] == "STAY-ORDER-1"

    case = client.get("/cases/C-APP-STAY").json()
    assert case["audit"][-1]["action"] == "appeal_stay_recorded"
    events = client.get("/events", params={"case_id": "C-APP-STAY"}).json()
    assert [event["event_type"] for event in events] == ["appeal_stay_recorded"]


# --- Outcome ----------------------------------------------------------------

def test_outcome_requires_named_guard_role_and_configured_code(client, database_path):
    _case("C-APP-OUT", database_path)
    no_guard = client.post(
        "/cases/C-APP-OUT/appeal/outcome", json=_outcome_body()
    )
    assert no_guard.status_code == 409
    assert OUTCOME_GUARD in no_guard.json()["detail"]

    _set_guard(client, "C-APP-OUT", OUTCOME_GUARD)
    bad_code = client.post(
        "/cases/C-APP-OUT/appeal/outcome", json=_outcome_body(outcome="MADE_UP")
    )
    assert bad_code.status_code == 400

    wrong_role = client.post(
        "/cases/C-APP-OUT/appeal/outcome",
        json=_outcome_body(actor_role="REGISTRY"),
    )
    assert wrong_role.status_code == 403

    valid = client.post("/cases/C-APP-OUT/appeal/outcome", json=_outcome_body())
    assert valid.status_code == 200, valid.text
    assert valid.json()["outcome_label"]

    status = client.get("/cases/C-APP-OUT/appeal").json()
    assert status["outcome"]["outcome"] == "UPHELD"
    case = client.get("/cases/C-APP-OUT").json()
    assert case["audit"][-1]["action"] == "appeal_outcome_recorded"
    events = client.get("/events", params={"case_id": "C-APP-OUT"}).json()
    assert [event["event_type"] for event in events] == ["appeal_outcome_recorded"]


# --- Transition hardening ---------------------------------------------------

def test_close_requires_outcome_after_appeal_filed(client, database_path):
    _case("C-APP-CLOSE", database_path)
    assert client.post(
        "/cases/C-APP-CLOSE/enforcement/recovery",
        json={
            "action": "DEMAND",
            "amount_recovered": "50000",
            "recovered_at": FILED.isoformat(),
            "reference": "PAYMENT-REF-APPEAL",
            "recorded_by": "enf-1",
            "actor_id": "enf-1",
            "actor_role": "ENFORCEMENT",
        },
    ).status_code == 200

    assert client.post(
        "/cases/C-APP-CLOSE/appeal/filing", json=_filing_body()
    ).status_code == 200

    blocked = client.post(
        "/cases/C-APP-CLOSE/transitions",
        json={"action": "close", "actor_id": "enf-1", "actor_role": "ENFORCEMENT"},
    )
    assert blocked.status_code == 409
    assert "outcome" in blocked.json()["detail"].lower()

    _set_guard(client, "C-APP-CLOSE", OUTCOME_GUARD)
    assert client.post(
        "/cases/C-APP-CLOSE/appeal/outcome", json=_outcome_body()
    ).status_code == 200

    allowed = client.post(
        "/cases/C-APP-CLOSE/transitions",
        json={"action": "close", "actor_id": "enf-1", "actor_role": "ENFORCEMENT"},
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["state"] == State.CLOSED.value

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-APP-CLOSE").verify_audit()
    finally:
        connection.close()


def test_missing_case_returns_404(client):
    response = client.post(
        "/cases/C-APP-MISSING/appeal/filing", json=_filing_body()
    )
    assert response.status_code == 404
