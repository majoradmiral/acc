"""Charge-sheet draft artifact — tests written before implementation."""
from __future__ import annotations

from datetime import datetime, timezone

from app.db import connect, load_case, save_case, transaction
from app.domain.state_machine import Case, State

PREPARED = datetime(2026, 4, 1, 9, 0, tzinfo=timezone.utc)
FILE_GUARDS = (
    ("ledger_reviewed", "INVESTIGATOR"),
    ("no_unverified_figures", "INVESTIGATOR"),
    ("charges_approved", "PROSECUTOR"),
    ("affidavit_sworn", "PROSECUTOR"),
)


def _case(case_id: str, database_path: str, state: State = State.UNDER_INVESTIGATION) -> None:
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


def _draft_body(**overrides) -> dict:
    body = {
        "counts": [
            {
                "provision": "CLIENT_FUNDS",
                "particulars": "The advocate failed to remit client funds after written demand.",
                "evidence_refs": ["EV-1", "EV-2"],
            }
        ],
        "prepared_by": "prosecutor-1",
        "prepared_at": PREPARED.isoformat(),
        "notes": None,
        "actor_id": "pros-1",
        "actor_role": "PROSECUTOR",
    }
    body.update(overrides)
    return body


# --- Domain -----------------------------------------------------------------

def test_domain_validates_charge_sheet_counts():
    from app.config import CHARGE_PROVISIONS
    from app.domain.charge_sheet import (
        ChargeCount,
        ChargeSheetDraft,
        ChargeSheetError,
        validate_draft,
    )

    assert CHARGE_PROVISIONS  # official wording is TO CONFIRM in config
    count = ChargeCount("CLIENT_FUNDS", "Detailed particulars of the failure to account.",
                        ("EV-1",))
    good = ChargeSheetDraft((count,), "prosecutor-1", PREPARED, None)
    validate_draft(good, allowed_provisions=CHARGE_PROVISIONS)

    bad = [
        ChargeSheetDraft((), "prosecutor-1", PREPARED, None),
        ChargeSheetDraft((ChargeCount("CLIENT_FUNDS", "  ", ("EV-1",)),),
                         "prosecutor-1", PREPARED, None),
        ChargeSheetDraft((ChargeCount("MADE_UP", "Detailed particulars here.", ("EV-1",)),),
                         "prosecutor-1", PREPARED, None),
        ChargeSheetDraft((ChargeCount("CLIENT_FUNDS", "Detailed particulars here.", ()),),
                         "prosecutor-1", PREPARED, None),
        ChargeSheetDraft((count, count), "prosecutor-1", PREPARED, None),
        ChargeSheetDraft((count,), "  ", PREPARED, None),
    ]
    for draft in bad:
        try:
            validate_draft(draft, allowed_provisions=CHARGE_PROVISIONS)
        except ChargeSheetError:
            continue
        raise AssertionError(f"invalid draft accepted: {draft}")


# --- Drafting ----------------------------------------------------------------

def test_draft_requires_role_and_investigation_state(client, database_path):
    _case("C-CS-ROLE", database_path)
    denied = client.post(
        "/cases/C-CS-ROLE/charge-sheet/draft",
        json=_draft_body(actor_role="COMPLAINANT"),
    )
    assert denied.status_code == 403, denied.text

    _case("C-CS-STATE", database_path, state=State.SUBMITTED)
    blocked = client.post(
        "/cases/C-CS-STATE/charge-sheet/draft", json=_draft_body()
    )
    assert blocked.status_code == 409


def test_draft_validates_counts_and_uses_config_provision_label(client, database_path):
    from app.config import CHARGE_PROVISIONS

    _case("C-CS-VALIDATE", database_path)
    bad = client.post(
        "/cases/C-CS-VALIDATE/charge-sheet/draft",
        json=_draft_body(counts=[{
            "provision": "MADE_UP",
            "particulars": "Detailed particulars here.",
            "evidence_refs": ["EV-1"],
        }]),
    )
    assert bad.status_code == 400

    response = client.post(
        "/cases/C-CS-VALIDATE/charge-sheet/draft", json=_draft_body()
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "DRAFT"
    assert data["counts"][0]["provision_label"] == CHARGE_PROVISIONS["CLIENT_FUNDS"]

    status = client.get("/cases/C-CS-VALIDATE/charge-sheet").json()
    assert status["draft"]["prepared_by"] == "prosecutor-1"
    assert status["draft"]["counts"][0]["evidence_refs"] == ["EV-1", "EV-2"]


def test_draft_writes_audit_and_outbox(client, database_path):
    _case("C-CS-AUDIT", database_path)
    response = client.post(
        "/cases/C-CS-AUDIT/charge-sheet/draft", json=_draft_body()
    )
    assert response.status_code == 200, response.text
    case = client.get("/cases/C-CS-AUDIT").json()
    assert case["audit"][-1]["action"] == "charge_sheet_drafted"
    events = client.get("/events", params={"case_id": "C-CS-AUDIT"}).json()
    assert [event["event_type"] for event in events] == ["charge_sheet_drafted"]

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-CS-AUDIT").verify_audit()
    finally:
        connection.close()


# --- Filing ------------------------------------------------------------------

def test_filing_requires_draft_and_all_named_human_guards(client, database_path):
    _case("C-CS-GUARDS", database_path)
    body = {"actor_id": "pros-1", "actor_role": "PROSECUTOR"}

    no_draft = client.post("/cases/C-CS-GUARDS/charge-sheet/file", json=body)
    assert no_draft.status_code == 409

    assert client.post(
        "/cases/C-CS-GUARDS/charge-sheet/draft", json=_draft_body()
    ).status_code == 200
    for guard, role in FILE_GUARDS[:-1]:
        _set_guard(client, "C-CS-GUARDS", guard, role)
    missing = client.post("/cases/C-CS-GUARDS/charge-sheet/file", json=body)
    assert missing.status_code == 409
    assert "affidavit_sworn" in missing.json()["detail"]

    wrong_role = client.post(
        "/cases/C-CS-GUARDS/charge-sheet/file",
        json={"actor_id": "inv-1", "actor_role": "INVESTIGATOR"},
    )
    assert wrong_role.status_code == 403


def test_filing_records_state_change_audit_and_outbox(client, database_path):
    _case("C-CS-FILE", database_path)
    assert client.post(
        "/cases/C-CS-FILE/charge-sheet/draft", json=_draft_body()
    ).status_code == 200
    for guard, role in FILE_GUARDS:
        _set_guard(client, "C-CS-FILE", guard, role)

    response = client.post(
        "/cases/C-CS-FILE/charge-sheet/file",
        json={"actor_id": "pros-1", "actor_role": "PROSECUTOR"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["state"] == State.CHARGES_FILED.value

    status = client.get("/cases/C-CS-FILE/charge-sheet").json()
    assert status["draft"]["status"] == "FILED"
    case = client.get("/cases/C-CS-FILE").json()
    assert case["audit"][-1]["action"] == "file_charges"
    events = client.get("/events", params={"case_id": "C-CS-FILE"}).json()
    assert [event["event_type"] for event in events] == [
        "charge_sheet_drafted", "charges_filed"
    ]

    connection = connect(database_path)
    try:
        assert load_case(connection, "C-CS-FILE").verify_audit()
    finally:
        connection.close()

    redraft = client.post(
        "/cases/C-CS-FILE/charge-sheet/draft", json=_draft_body()
    )
    assert redraft.status_code == 409


def test_generic_transition_cannot_bypass_charge_sheet_draft(client, database_path):
    _case("C-CS-BYPASS", database_path)
    for guard, role in FILE_GUARDS:
        _set_guard(client, "C-CS-BYPASS", guard, role)
    response = client.post(
        "/cases/C-CS-BYPASS/transitions",
        json={"action": "file_charges", "actor_id": "pros-1",
              "actor_role": "PROSECUTOR"},
    )
    assert response.status_code == 409
    assert "draft" in response.json()["detail"].lower()


def test_missing_case_returns_404(client):
    response = client.post(
        "/cases/C-CS-MISSING/charge-sheet/draft", json=_draft_body()
    )
    assert response.status_code == 404
