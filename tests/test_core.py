from datetime import date, datetime, timezone
from decimal import Decimal
import pytest

from app.domain.evidence import ingest, verify
from app.domain.ledger import Direction, Entry, reconcile
from app.domain.state_machine import Case, Role, State, TransitionError


def entries(confidence=None):
    return [
        Entry(date(2026, 1, 10), Decimal("4500000"),
              Direction.RECEIVED_FROM_CLIENT, "Land sale proceeds", "EV-1", 1),
        Entry(date(2026, 2, 20), Decimal("1200000"),
              Direction.REFUNDED_TO_CLIENT, "Remitted to client", "EV-2", 2,
              ocr_confidence=confidence),
    ]


def test_demo_gap_is_exact():
    result = reconcile(entries())
    assert result["unaccounted_gap"] == Decimal("3300000")
    assert result["status"] == "UNACCOUNTED_FUNDS"
    assert result["complete"]


def test_low_confidence_excluded_and_blocks_completion():
    result = reconcile(entries(0.55))
    assert result["unaccounted_gap"] == Decimal("4500000")
    assert not result["complete"]
    assert result["needs_human_review"]


def test_human_verification_admits_entry():
    source = entries(0.55)
    verified = Entry(**{**source[1].__dict__, "human_verified": True})
    assert reconcile([source[0], verified])["unaccounted_gap"] == Decimal("3300000")


def test_round_sum_and_unexplained_flags():
    source = entries() + [
        Entry(date(2026, 3, 1), Decimal("500000"),
              Direction.UNEXPLAINED_WITHDRAWAL, "Cash", "EV-3", 1)
    ]
    kinds = {kind for kind, *_ in reconcile(source)["red_flags"]}
    assert {"UNEXPLAINED_WITHDRAWAL", "ROUND_SUM"} <= kinds


def test_rejects_float_style_bad_input():
    with pytest.raises(ValueError):
        reconcile([
            Entry(date(2026, 1, 1), Decimal("-5"),
                  Direction.RECEIVED_FROM_CLIENT, "x", "EV-1")
        ])


def run_to_charges():
    case = Case("C1")
    now = datetime(2026, 3, 1, tzinfo=timezone.utc)
    case.flags.add("jurisdiction_confirmed_by_human")
    case.apply("register", "reg1", Role.REGISTRY, now)
    case.flags.add("notice_approved")
    case.apply("issue_notice", "inv1", Role.INVESTIGATOR, now)
    case.apply("begin_investigation", "inv1", Role.INVESTIGATOR, now)
    return case, now


def test_notice_sets_deadline_and_audit_chain():
    case, now = run_to_charges()
    assert (case.deadlines["advocate_response"] - now).days == 14
    assert case.verify_audit()
    case.audit[0]["actor_id"] = "attacker"
    assert not case.verify_audit()


def test_cannot_file_charges_without_human_guards():
    case, now = run_to_charges()
    with pytest.raises(TransitionError):
        case.apply("file_charges", "pros1", Role.PROSECUTOR, now)
    case.flags |= {"ledger_reviewed", "charges_approved", "affidavit_sworn"}
    with pytest.raises(TransitionError):
        case.apply("file_charges", "pros1", Role.PROSECUTOR, now)
    case.flags.add("no_unverified_figures")
    assert case.apply("file_charges", "pros1", Role.PROSECUTOR, now) == State.CHARGES_FILED


def test_wrong_role_and_skipping_states_rejected():
    case = Case("C2")
    with pytest.raises(TransitionError):
        case.apply("register", "x", Role.COMPLAINANT)
    with pytest.raises(TransitionError):
        case.apply("file_charges", "x", Role.PROSECUTOR)


def test_evidence_tamper_detected():
    item = ingest("EV-1", "statement.pdf", b"original", "complainant1")
    assert verify(item, b"original")
    assert not verify(item, b"tampered")
