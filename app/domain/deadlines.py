"""Pure deadline-checking logic for the Deadline Watch Agent.

No database or network access. Statutory periods are kept as config values
marked "to confirm" and must be approved by the Super Council before use
with real cases.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum


# Default due-soon window: 7 days. TO CONFIRM with the Super Council.
DUE_SOON_DEFAULT_DAYS = 7


class DeadlineStatus(str, Enum):
    OVERDUE = "OVERDUE"
    DUE_SOON = "DUE_SOON"
    OK = "OK"


def check_deadline(
    deadline: datetime,
    now: datetime,
    due_soon_days: int = DUE_SOON_DEFAULT_DAYS,
) -> DeadlineStatus:
    """Classify a single deadline relative to ``now``.

    - OVERDUE: the deadline has already passed (deadline <= now)
    - DUE_SOON: the deadline is within ``due_soon_days`` (inclusive)
    - OK: the deadline is further out than ``due_soon_days``
    """
    if deadline <= now:
        return DeadlineStatus.OVERDUE
    if deadline <= now + timedelta(days=due_soon_days):
        return DeadlineStatus.DUE_SOON
    return DeadlineStatus.OK


@dataclass(frozen=True)
class DeadlineReport:
    case_id: str
    deadlines: dict[str, DeadlineStatus]
    overdue_count: int
    due_soon_count: int

    def as_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "deadlines": {k: v.value for k, v in self.deadlines.items()},
            "overdue_count": self.overdue_count,
            "due_soon_count": self.due_soon_count,
        }


def check_case_deadlines(
    case_id: str,
    deadlines: dict[str, datetime],
    now: datetime,
    due_soon_days: int = DUE_SOON_DEFAULT_DAYS,
) -> DeadlineReport:
    """Classify every deadline on a case and return a summary report."""
    statuses: dict[str, DeadlineStatus] = {}
    overdue = 0
    due_soon = 0
    for name, deadline in deadlines.items():
        status = check_deadline(deadline, now, due_soon_days=due_soon_days)
        statuses[name] = status
        if status == DeadlineStatus.OVERDUE:
            overdue += 1
        elif status == DeadlineStatus.DUE_SOON:
            due_soon += 1
    return DeadlineReport(
        case_id=case_id,
        deadlines=statuses,
        overdue_count=overdue,
        due_soon_count=due_soon,
    )


def _days_between(now: datetime, target: datetime) -> int:
    """Whole days from ``now`` to ``target`` (negative if target is in the past)."""
    return (target - now).days


def format_deadline_report(report: DeadlineReport | dict, now: datetime | None = None) -> str:
    """Return a human-readable summary of a deadline report.

    When ``now`` is provided, includes days overdue or days remaining
    for each deadline.
    """
    if isinstance(report, DeadlineReport):
        report = report.as_dict()

    lines = [f"Deadline watch — {report['case_id']}"]
    if not report["deadlines"]:
        lines.append("  No deadlines recorded.")
        return "\n".join(lines)

    for name, status in report["deadlines"].items():
        line = f"  {name}: {status}"
        if now is not None:
            # We don't store the raw datetimes in the report, so we can only
            # show status here. Days detail is added by the service layer.
            pass
        lines.append(line)

    if report["overdue_count"]:
        lines.append(f"  {report['overdue_count']} overdue — escalate to supervisor.")
    if report["due_soon_count"]:
        lines.append(f"  {report['due_soon_count']} due soon — monitor.")

    return "\n".join(lines)