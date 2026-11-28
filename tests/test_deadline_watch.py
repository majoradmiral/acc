"""Deadline Watch Agent — domain-level deadline checking.

Tests cover the pure domain logic for classifying case deadlines as
OVERDUE, DUE_SOON, or OK. Advisory only: never transitions case state.
"""
from __future__ import annotations

from datetime import datetime

import pytest

from app.db import connect, load_case
from app.domain.deadlines import (
    DeadlineStatus,
    check_case_deadlines,
    check_deadline,
    format_deadline_report,
)
from app.domain.state_machine import State


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


def test_check_deadline_overdue():
    """A deadline in the past is OVERDUE."""
    now = _dt("2026-03-15T10:00:00+00:00")
    deadline = _dt("2026-03-10T10:00:00+00:00")  # 5 days overdue
    status = check_deadline(deadline, now)
    assert status == DeadlineStatus.OVERDUE


def test_check_deadline_due_soon():
    """A deadline within the due-soon window is DUE_SOON."""
    now = _dt("2026-03-15T10:00:00+00:00")
    deadline = _dt("2026-03-18T10:00:00+00:00")  # 3 days away, within 7-day window
    status = check_deadline(deadline, now, due_soon_days=7)
    assert status == DeadlineStatus.DUE_SOON


def test_check_deadline_ok():
    """A deadline far in the future is OK."""
    now = _dt("2026-03-15T10:00:00+00:00")
    deadline = _dt("2026-04-01T10:00:00+00:00")  # 17 days away
    status = check_deadline(deadline, now, due_soon_days=7)
    assert status == DeadlineStatus.OK


def test_check_deadline_exactly_at_boundary_is_due_soon():
    """A deadline exactly due_soon_days away is DUE_SOON (boundary inclusive)."""
    now = _dt("2026-03-15T10:00:00+00:00")
    deadline = _dt("2026-03-22T10:00:00+00:00")  # exactly 7 days
    status = check_deadline(deadline, now, due_soon_days=7)
    assert status == DeadlineStatus.DUE_SOON


def test_check_deadline_exactly_now_is_overdue():
    """A deadline exactly at now is OVERDUE (no time remaining)."""
    now = _dt("2026-03-15T10:00:00+00:00")
    deadline = _dt("2026-03-15T10:00:00+00:00")
    status = check_deadline(deadline, now)
    assert status == DeadlineStatus.OVERDUE


def test_check_case_deadlines_no_deadlines():
    """A case with no deadlines returns an empty report."""
    case_id = "C-NO-DEADLINES"
    now = _dt("2026-03-15T10:00:00+00:00")
    report = check_case_deadlines(case_id, {}, now)
    assert report.case_id == case_id
    assert report.overdue_count == 0
    assert report.due_soon_count == 0
    assert report.deadlines == {}


def test_check_case_deadlines_mixed():
    """A case with mixed deadline statuses reports correct counts."""
    case_id = "C-MIXED"
    now = _dt("2026-03-15T10:00:00+00:00")
    deadlines = {
        "advocate_response": _dt("2026-03-10T10:00:00+00:00"),  # overdue
        "appeal_deadline": _dt("2026-03-18T10:00:00+00:00"),    # due soon (7-day window)
        "other_deadline": _dt("2026-04-01T10:00:00+00:00"),     # ok
    }
    report = check_case_deadlines(case_id, deadlines, now, due_soon_days=7)
    assert report.case_id == case_id
    assert report.overdue_count == 1
    assert report.due_soon_count == 1
    assert report.deadlines["advocate_response"] == DeadlineStatus.OVERDUE
    assert report.deadlines["appeal_deadline"] == DeadlineStatus.DUE_SOON
    assert report.deadlines["other_deadline"] == DeadlineStatus.OK


def test_format_deadline_report_includes_overdue():
    """The formatted report lists overdue deadlines."""
    case_id = "C-GOLDEN"
    now = _dt("2026-03-15T10:00:00+00:00")
    deadlines = {
        "advocate_response": _dt("2026-03-10T10:00:00+00:00"),  # 5 days overdue
    }
    report = check_case_deadlines(case_id, deadlines, now)
    text = format_deadline_report(report)
    assert "OVERDUE" in text
    assert "advocate_response" in text
    assert "1 overdue" in text


def test_format_deadline_report_includes_due_soon():
    """The formatted report lists due-soon deadlines."""
    case_id = "C-GOLDEN"
    now = _dt("2026-03-15T10:00:00+00:00")
    deadlines = {
        "appeal_deadline": _dt("2026-03-18T10:00:00+00:00"),  # 3 days remaining
    }
    report = check_case_deadlines(case_id, deadlines, now, due_soon_days=7)
    text = format_deadline_report(report)
    assert "DUE_SOON" in text
    assert "appeal_deadline" in text
    assert "1 due soon" in text


def test_default_due_soon_window_is_seven_days():
    """The default due-soon window is 7 days (to confirm with council)."""
    now = _dt("2026-03-15T10:00:00+00:00")
    deadline = _dt("2026-03-20T10:00:00+00:00")  # 5 days away
    assert check_deadline(deadline, now) == DeadlineStatus.DUE_SOON
    deadline = _dt("2026-03-23T10:00:00+00:00")  # 8 days away
    assert check_deadline(deadline, now) == DeadlineStatus.OK


# --- Service layer tests -----------------------------------------------------

from app.control_plane import db as cp_db
from app.services.deadlines import get_all_deadline_reports, write_deadline_drafts


def _seed_case_with_deadline(connection, case_id, state, deadlines, flags=None):
    from app.domain.state_machine import Case, Role
    from app.db import save_case, transaction

    case = Case(case_id)
    case.state = state
    if flags:
        case.flags = set(flags)
    case.deadlines = deadlines
    with transaction(connection):
        save_case(connection, case)


def test_service_reports_overdue_deadline(client, database_path):
    """The service flags overdue advocate_response deadlines."""
    connection = connect(database_path)
    try:
        now = _dt("2026-03-15T10:00:00+00:00")
        _seed_case_with_deadline(
            connection,
            "C-SVC-OVERDUE",
            State.NOTICE_ISSUED,
            {"advocate_response": _dt("2026-03-10T10:00:00+00:00")},
        )
        reports = get_all_deadline_reports(connection, now)
        by_case = {r.case_id: r for r in reports}
        assert "C-SVC-OVERDUE" in by_case
        assert by_case["C-SVC-OVERDUE"].overdue_count == 1
        assert by_case["C-SVC-OVERDUE"].deadlines["advocate_response"] == DeadlineStatus.OVERDUE
    finally:
        connection.close()


def test_service_reports_due_soon_deadline(client, database_path):
    """The service flags deadlines due within the window."""
    connection = connect(database_path)
    try:
        now = _dt("2026-03-15T10:00:00+00:00")
        _seed_case_with_deadline(
            connection,
            "C-SVC-SOON",
            State.APPEAL_WINDOW,
            {"appeal_deadline": _dt("2026-03-18T10:00:00+00:00")},
        )
        reports = get_all_deadline_reports(connection, now, due_soon_days=7)
        by_case = {r.case_id: r for r in reports}
        assert "C-SVC-SOON" in by_case
        assert by_case["C-SVC-SOON"].due_soon_count == 1
    finally:
        connection.close()


def test_service_skips_cases_without_deadlines(client, database_path):
    """Cases with no deadlines produce no report entries."""
    connection = connect(database_path)
    try:
        now = _dt("2026-03-15T10:00:00+00:00")
        _seed_case_with_deadline(
            connection,
            "C-SVC-NONE",
            State.REGISTERED,
            {},
        )
        reports = get_all_deadline_reports(connection, now)
        assert all(r.case_id != "C-SVC-NONE" for r in reports)
    finally:
        connection.close()


def test_service_does_not_modify_case_state(client, database_path):
    """The deadline watch service is read-only on case state."""
    connection = connect(database_path)
    try:
        now = _dt("2026-03-15T10:00:00+00:00")
        _seed_case_with_deadline(
            connection,
            "C-SVC-IMMUTABLE",
            State.NOTICE_ISSUED,
            {"advocate_response": _dt("2026-03-10T10:00:00+00:00")},
        )
        before = load_case(connection, "C-SVC-IMMUTABLE")
        get_all_deadline_reports(connection, now)
        after = load_case(connection, "C-SVC-IMMUTABLE")
        assert before.state == after.state
        assert before.flags == after.flags
        assert before.deadlines == after.deadlines
    finally:
        connection.close()


def test_write_deadline_drafts_creates_control_plane_drafts(client, database_path):
    """Writing drafts creates cp_drafts entries for overdue deadlines."""
    connection = connect(database_path)
    try:
        now = _dt("2026-03-15T10:00:00+00:00")
        _seed_case_with_deadline(
            connection,
            "C-SVC-DRAFT",
            State.NOTICE_ISSUED,
            {"advocate_response": _dt("2026-03-10T10:00:00+00:00")},
        )
        reports = get_all_deadline_reports(connection, now)
        drafts_written = write_deadline_drafts(
            connection,
            reports,
            actor_id="system-deadline-watch",
            agent_version="DWA/0.1",
        )
        assert len(drafts_written) >= 1
        draft = drafts_written[0]
        assert draft["agent"] == "DWA"
        assert draft["case_id"] == "C-SVC-DRAFT"
        assert draft["draft_kind"] == "deadline_notification"
        assert draft["status"] == "pending"
    finally:
        connection.close()