"""Structured sanction and disposal record — tests written before implementation."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.db import connect, load_case, save_case, transaction
from app.domain.state_machine import Case, State

IMPOSED = datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc)


def _case(
    case_id: str, database_path: str, state: State = State.DETERMINED, guard: bool = False
) -> None:
    connection = connect(database_path)
    try:
        with transaction(connection):
            case = Case(case_id, state=state)
            if guard:
                case.flags.add("ruling_signed")
            save_case(connection, case)
    finally:
        connection.close()


def _set_guard(client, case_id: str, guard: str, role: str = "TRIBUNAL") -> None:
    response = client.post(
        f"/cases/{case_id}/guards",
        json={"guard": guard, "actor_id": "tribunal-1", "actor_role": role},
    )
    assert response.status_code == 200, response.text


def _sanction_body(**overrides) -> dict:
    body = {
        "kind": "REPRIMAND",
        "summary": "The advocate is reprimanded for failing to account for client funds.",
        "amount": None,
        "duration_days": None,
        "imposed_by": "tribunal-1",
        "imposed_at": IMPOSED.isoformat(),
        "ruling_reference": "RULING-2026-01",
        "actor_id": "tribunal-1",
        "actor_role": "TRIBUNAL",
    }
    body.update(overrides)
    return body


# --- Domain -----------------------------------------------------------------

def test_domain_validates_sanction_against_config_limits():
    from app.config import (
        SANCTION_AMOUNT_LIMIT,
        SANCTION_MAX_SUSPENSION_DAYS,
        SANCTION_TYPES,
    )
    from app.domain.sanction import Sanction, SanctionError, validate_sanction

    assert SANCTION_AMOUNT_LIMIT > 0 and SANCTION_MAX_SUSPENSION_DAYS > 0
    good = Sanction("REPRIMAND", "Detailed sanction summary with reasons.", None, None,
                    "tribunal-1", IMPOSED, "RULING-1")
    validate_sanction(
        good,
        allowed_types=SANCTION_TYPES,
        amount_limit=SANCTION_AMOUNT_LIMIT,
        max_suspension_days=SANCTION_MAX_SUSPENSION_DAYS,
    )
    assert SANCTION_TYPES["REPRIMAND"]

    bad = [
        Sanction("REPRIMAND", "  ", None, None, "tribunal-1", IMPOSED, "RULING-1"),
        Sanction("MADE_UP", "Detailed sanction summary with reasons.", None, None,
                 "tribunal-1", IMPOSED, "RULING-1"),
        Sanction("FINE", "Detailed sanction summary with reasons.", None, None,
                 "tribunal-1", IMPOSED, "RULING-1"),
        Sanction("FINE", "Detailed sanction summary with reasons.", Decimal("0"), None,
                 "tribunal-1", IMPOSED, "RULING-1"),
        Sanction("FINE", "Detailed sanction summary with reasons.",
                 SANCTION_AMOUNT_LIMIT + Decimal("1"), None,
                 "tribunal-1", IMPOSED, "RULING-1"),
        Sanction("SUSPENSION", "Detailed sanction summary with reasons.", None, None,
                 "tribunal-1", IMPOSED, "RULING-1"),
        Sanction("SUSPENSION", "Detailed sanction summary with reasons.", None,
                 SANCTION_MAX_SUSPENSION_DAYS + 1,
                 "tribunal-1", IMPOSED, "RULING-1"),
        Sanction("REPRIMAND", "Detailed sanction summary with reasons.", None, None,
                 "  ", IMPOSED, "RULING-1"),
        Sanction("REPRIMAND", "Detailed sanction summary with reasons.", None, None,
                 "tribunal-1", IMPOSED, "  "),
    ]
    for sanction in bad:
        try:
            validate_sanction(
                sanction,
                allowed_types=SANCTION_TYPES,
                amount_limit=SANCTION_AMOUNT_LIMIT,
                max_suspension_days=SANCTION_MAX_SUSPENSION_DAYS,
            )
        except SanctionError:
            continue
        raise AssertionError(f"invalid sanction accepted: {sanction}")


# --- Recording ---------------------------------------------------------------

def test_recording_requires_role_ruling_guard_and_determined_state(client, database_path):
    _case("C-SAN-ROLE", database_path, guard=True)
    denied = client.post(
        "/cases/C-SAN-ROLE/sanctions",
        json=_sanction_body(actor_role="INVESTIGATOR"),
    )
    assert denied.status_code == 403, denied.text

    _case("C-SAN-GUARD", database_path)
    no_guard = client.post(
        "/cases/C-SAN-GUARD/sanctions", json=_sanction_body()
    )
    assert no_guard.status_code == 409
    assert "ruling_signed" in no_guard.json()["detail"]

    _case("C-SAN-STATE", database_path, state=State.SUBMITTED, guard=True)
    wrong_state = client.post(
        "/cases/C-SAN-STATE/sanctions", json=_sanction_body()
    )
    assert wrong_state.status_code == 409


def test_recording_validates_sanction_data(client, database_path):
    _case("C-SAN-VALIDATE", database_path, guard=True)
    bad = client.post(
        "/cases/C-SAN-VALIDATE/sanctions",
        json=_sanction_body(kind="MADE_UP"),
    )
    assert bad.status_code == 400
    assert client.get("/cases/C-SAN-VALIDATE/sanctions").json()["sanctions"] == []


def test_sanction_record_writes_audit_and_outbox(client, database_path):
    _case("C-SAN-OK", database_path, guard=True)
    response = client.post(
        "/cases/C-SAN-OK/sanctions",
        json=_sanction_body(
            kind="FINE",
            summary="A fine is imposed for the unexplained shortfall in client funds.",
            amount="50000",
        ),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["kind"] == "FINE"
    assert data["amount"] == "50000"
    assert data["provision_label"]

    listed = client.get("/cases/C-SAN-OK/sanctions").json()["sanctions"]
    assert len(listed) == 1
    assert listed[0]["ruling_reference"] == "RULING-2026-01"

    case = client.get("/cases/C-SAN-OK").json()
    assert case["audit"][-1]["action"] == "sanction_recorded"
    events = client.get("/events", params={"case_id": "C-SAN-OK"}).json()
    assert [event["event_type"] for event in events] == ["sanction_recorded"]

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-SAN-OK").verify_audit()
    finally:
        connection.close()


def test_generic_appeal_window_transition_requires_a_sanction(client, database_path):
    _case("C-SAN-DISPOSE", database_path, guard=True)
    blocked = client.post(
        "/cases/C-SAN-DISPOSE/transitions",
        json={"action": "open_appeal_window", "actor_id": "enf-1",
              "actor_role": "ENFORCEMENT"},
    )
    assert blocked.status_code == 409
    assert "sanction" in blocked.json()["detail"].lower()

    assert client.post(
        "/cases/C-SAN-DISPOSE/sanctions", json=_sanction_body()
    ).status_code == 200
    allowed = client.post(
        "/cases/C-SAN-DISPOSE/transitions",
        json={"action": "open_appeal_window", "actor_id": "enf-1",
              "actor_role": "ENFORCEMENT"},
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["state"] == State.APPEAL_WINDOW.value

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-SAN-DISPOSE").verify_audit()
    finally:
        connection.close()


def test_missing_case_returns_404(client):
    response = client.post(
        "/cases/C-SAN-MISSING/sanctions", json=_sanction_body()
    )
    assert response.status_code == 404
