"""Investigation findings and no-case path — tests written before implementation."""
from __future__ import annotations

from datetime import datetime, timezone

from app.db import connect, load_case, save_case, transaction
from app.domain.state_machine import Case, State

PREPARED = datetime(2026, 7, 1, 9, 0, tzinfo=timezone.utc)
FINDINGS_GUARD = "investigation_findings_approved_by_human"
NO_CASE_GUARD = "no_case_decision_approved_by_human"


def _case(case_id, database_path, state=State.UNDER_INVESTIGATION, guards=()):
    connection = connect(database_path)
    try:
        with transaction(connection):
            case = Case(case_id, state=state)
            case.flags.update(guards)
            save_case(connection, case)
    finally:
        connection.close()


def _set_guard(client, case_id: str, guard: str, role: str) -> None:
    response = client.post(
        f"/cases/{case_id}/guards",
        json={"guard": guard, "actor_id": "officer-1", "actor_role": role},
    )
    assert response.status_code == 200, response.text


def _findings_body(**overrides) -> dict:
    body = {
        "outcome": "NO_CASE",
        "summary": "The available evidence does not disclose professional misconduct.",
        "evidence_refs": ["EV-1", "EV-2"],
        "prepared_by": "inv-1",
        "prepared_at": PREPARED.isoformat(),
        "actor_id": "inv-1",
        "actor_role": "INVESTIGATOR",
    }
    body.update(overrides)
    return body


def _no_case_body(**overrides) -> dict:
    body = {
        "rationale": "The complaint is unsubstantiated after reviewing all evidence.",
        "grounds": ["insufficient_evidence"],
        "decided_by": "inv-1",
        "decided_at": PREPARED.isoformat(),
        "actor_id": "inv-1",
        "actor_role": "INVESTIGATOR",
    }
    body.update(overrides)
    return body


# --- Domain -----------------------------------------------------------------

def test_domain_validates_findings_and_no_case():
    from app.config import FINDING_OUTCOMES, NO_CASE_GROUNDS
    from app.domain.investigation import (
        InvestigationError,
        InvestigationFinding,
        NoCaseDecision,
        validate_finding,
        validate_no_case,
    )

    assert FINDING_OUTCOMES["NO_CASE"] and NO_CASE_GROUNDS
    good_finding = InvestigationFinding(
        "NO_CASE", "The evidence does not support the complaint.",
        ("EV-1",), "inv-1", PREPARED,
    )
    validate_finding(good_finding, allowed_outcomes=FINDING_OUTCOMES)
    good_decision = NoCaseDecision(
        "The complaint is not supported by the available evidence.",
        ("insufficient_evidence",), "inv-1", PREPARED,
    )
    validate_no_case(good_decision, allowed_grounds=NO_CASE_GROUNDS)

    for bad in (
        InvestigationFinding("MADE_UP", "Detailed findings with reasons here.",
                             ("EV-1",), "inv-1", PREPARED),
        InvestigationFinding("NO_CASE", "  ", ("EV-1",), "inv-1", PREPARED),
        InvestigationFinding("NO_CASE", "Detailed findings with reasons here.",
                             (), "inv-1", PREPARED),
        InvestigationFinding("NO_CASE", "Detailed findings with reasons here.",
                             ("EV-1",), "  ", PREPARED),
    ):
        try:
            validate_finding(bad, allowed_outcomes=FINDING_OUTCOMES)
        except InvestigationError:
            continue
        raise AssertionError(f"invalid finding accepted: {bad}")

    for bad in (
        NoCaseDecision("  ", ("insufficient_evidence",), "inv-1", PREPARED),
        NoCaseDecision("The complaint is not supported.", (), "inv-1", PREPARED),
        NoCaseDecision("The complaint is not supported.", ("made_up",), "inv-1", PREPARED),
        NoCaseDecision("The complaint is not supported.",
                       ("insufficient_evidence", "insufficient_evidence"),
                       "inv-1", PREPARED),
        NoCaseDecision("The complaint is not supported.",
                       ("insufficient_evidence",), "  ", PREPARED),
    ):
        try:
            validate_no_case(bad, allowed_grounds=NO_CASE_GROUNDS)
        except InvestigationError:
            continue
        raise AssertionError(f"invalid no-case decision accepted: {bad}")


def test_investigation_guards_are_named_and_role_limited():
    from app.domain.guards import GuardError, validate_guard
    from app.domain.state_machine import Role

    validate_guard(FINDINGS_GUARD, Role.INVESTIGATOR)
    validate_guard(NO_CASE_GUARD, Role.INVESTIGATOR)
    validate_guard(NO_CASE_GUARD, Role.PROSECUTOR)
    for guard in (FINDINGS_GUARD, NO_CASE_GUARD):
        for role in (Role.COMPLAINANT, Role.REGISTRY):
            try:
                validate_guard(guard, role)
            except GuardError:
                continue
            raise AssertionError(f"wrong role accepted for {guard}: {role}")


# --- Findings ----------------------------------------------------------------

def test_findings_require_role_guard_state_and_validation(client, database_path):
    _case("C-INV-ROLE", database_path, guards=(FINDINGS_GUARD,))
    denied = client.post(
        "/cases/C-INV-ROLE/investigation/findings",
        json=_findings_body(actor_role="COMPLAINANT"),
    )
    assert denied.status_code == 403, denied.text

    _case("C-INV-GUARD", database_path)
    no_guard = client.post(
        "/cases/C-INV-GUARD/investigation/findings", json=_findings_body()
    )
    assert no_guard.status_code == 409
    assert FINDINGS_GUARD in no_guard.json()["detail"]

    _case("C-INV-STATE", database_path, state=State.SUBMITTED,
          guards=(FINDINGS_GUARD,))
    wrong_state = client.post(
        "/cases/C-INV-STATE/investigation/findings", json=_findings_body()
    )
    assert wrong_state.status_code == 409

    _case("C-INV-VALIDATE", database_path, guards=(FINDINGS_GUARD,))
    bad = client.post(
        "/cases/C-INV-VALIDATE/investigation/findings",
        json=_findings_body(outcome="MADE_UP"),
    )
    assert bad.status_code == 400
    assert client.get("/cases/C-INV-VALIDATE/investigation").json()["findings"] is None


def test_findings_write_audit_outbox_and_block_duplicates(client, database_path):
    _case("C-INV-OK", database_path, guards=(FINDINGS_GUARD,))
    response = client.post(
        "/cases/C-INV-OK/investigation/findings", json=_findings_body()
    )
    assert response.status_code == 200, response.text
    assert response.json()["outcome_label"]

    status = client.get("/cases/C-INV-OK/investigation").json()
    assert status["findings"]["evidence_refs"] == ["EV-1", "EV-2"]
    assert status["no_case"] is None

    case = client.get("/cases/C-INV-OK").json()
    assert case["audit"][-1]["action"] == "investigation_findings_recorded"
    events = client.get("/events", params={"case_id": "C-INV-OK"}).json()
    assert [event["event_type"] for event in events] == [
        "investigation_findings_recorded"
    ]
    duplicate = client.post(
        "/cases/C-INV-OK/investigation/findings", json=_findings_body()
    )
    assert duplicate.status_code == 409

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-INV-OK").verify_audit()
    finally:
        connection.close()


# --- No-case path ------------------------------------------------------------

def test_no_case_requires_findings_guard_and_role(client, database_path):
    _case("C-INV-NC", database_path, guards=(FINDINGS_GUARD,))
    assert client.post(
        "/cases/C-INV-NC/investigation/findings", json=_findings_body()
    ).status_code == 200

    no_guard = client.post(
        "/cases/C-INV-NC/investigation/no-case", json=_no_case_body()
    )
    assert no_guard.status_code == 409
    assert NO_CASE_GUARD in no_guard.json()["detail"]

    _set_guard(client, "C-INV-NC", NO_CASE_GUARD, "INVESTIGATOR")
    wrong_role = client.post(
        "/cases/C-INV-NC/investigation/no-case",
        json=_no_case_body(actor_role="REGISTRY"),
    )
    assert wrong_role.status_code == 403

    bad_ground = client.post(
        "/cases/C-INV-NC/investigation/no-case",
        json=_no_case_body(grounds=["made_up"]),
    )
    assert bad_ground.status_code == 400


def test_no_case_requires_no_case_findings(client, database_path):
    _case("C-INV-SUB", database_path, guards=(FINDINGS_GUARD, NO_CASE_GUARD))
    assert client.post(
        "/cases/C-INV-SUB/investigation/findings",
        json=_findings_body(outcome="SUBSTANTIATED"),
    ).status_code == 200
    blocked = client.post(
        "/cases/C-INV-SUB/investigation/no-case", json=_no_case_body()
    )
    assert blocked.status_code == 409
    assert "no-case" in blocked.json()["detail"].lower()


def test_no_case_records_audit_and_outbox(client, database_path):
    _case("C-INV-DONE", database_path, guards=(FINDINGS_GUARD, NO_CASE_GUARD))
    assert client.post(
        "/cases/C-INV-DONE/investigation/findings", json=_findings_body()
    ).status_code == 200
    response = client.post(
        "/cases/C-INV-DONE/investigation/no-case", json=_no_case_body()
    )
    assert response.status_code == 200, response.text

    status = client.get("/cases/C-INV-DONE/investigation").json()
    assert status["no_case"]["grounds"] == ["insufficient_evidence"]

    case = client.get("/cases/C-INV-DONE").json()
    assert case["audit"][-1]["action"] == "no_case_decision_recorded"
    events = client.get("/events", params={"case_id": "C-INV-DONE"}).json()
    assert [event["event_type"] for event in events] == [
        "investigation_findings_recorded", "no_case_decision_recorded"
    ]

    duplicate = client.post(
        "/cases/C-INV-DONE/investigation/no-case", json=_no_case_body()
    )
    assert duplicate.status_code == 409


def test_no_case_blocks_charges_via_generic_transition(client, database_path):
    _case("C-INV-BLOCK", database_path, guards=(FINDINGS_GUARD, NO_CASE_GUARD))
    assert client.post(
        "/cases/C-INV-BLOCK/investigation/findings", json=_findings_body()
    ).status_code == 200
    assert client.post(
        "/cases/C-INV-BLOCK/investigation/no-case", json=_no_case_body()
    ).status_code == 200

    blocked = client.post(
        "/cases/C-INV-BLOCK/transitions",
        json={"action": "file_charges", "actor_id": "pros-1",
              "actor_role": "PROSECUTOR"},
    )
    assert blocked.status_code == 409
    assert "no-case" in blocked.json()["detail"].lower()


def test_missing_case_returns_404(client):
    response = client.post(
        "/cases/C-INV-MISSING/investigation/findings", json=_findings_body()
    )
    assert response.status_code == 404
