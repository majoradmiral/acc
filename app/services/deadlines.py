"""Deadline Watch service — monitors case deadlines and writes control-plane drafts.

Advisory only: reads case deadlines from the system of record and writes
notification drafts to Plane C. Never transitions case state.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime

from app.control_plane import db as cp_db
from app.control_plane.drafts import new_draft_id, save_draft
from app.db import all_cases, load_case, transaction
from app.domain.deadlines import check_case_deadlines

# Agent identifier used when writing control-plane drafts and interaction logs.
DWA_AGENT = "DWA"
DWA_AGENT_ROLE = "SYSTEM"


def get_all_deadline_reports(
    connection: sqlite3.Connection,
    now: datetime,
    due_soon_days: int = 7,
) -> list:
    """Check every case for overdue or due-soon deadlines.

    Returns a list of ``DeadlineReport`` objects, one per case that has at
    least one overdue or due-soon deadline. Cases without deadlines or with
    only OK deadlines are omitted.
    """
    reports = []
    case_rows = all_cases(connection)
    for row in case_rows:
        case_id = row["id"]
        case = load_case(connection, case_id)
        if case is None or not case.deadlines:
            continue
        report = check_case_deadlines(
            case_id, case.deadlines, now, due_soon_days=due_soon_days
        )
        if report.overdue_count > 0 or report.due_soon_count > 0:
            reports.append(report)
    return reports


def write_deadline_drafts(
    connection: sqlite3.Connection,
    reports: list,
    *,
    actor_id: str,
    agent_version: str = "DWA/0.1",
) -> list:
    """Write a control-plane draft for each report with overdue deadlines.

    Drafts contain pointers only (case_id, no case facts) plus advisory text.
    Returns the list of draft dicts written to ``cp_drafts``.
    """
    written = []
    with transaction(connection):
        for report in reports:
            if report.overdue_count == 0 and report.due_soon_count == 0:
                continue

            # Build advisory content from the report's public fields only.
            lines = [
                f"Deadline Watch — {report.case_id}",
                f"Agent: {DWA_AGENT} ({agent_version})",
                "",
            ]
            for name, status in report.deadlines.items():
                lines.append(f"  {name}: {status.value}")
            if report.overdue_count:
                lines.append(
                    f"  {report.overdue_count} overdue — escalate to supervisor."
                )
            if report.due_soon_count:
                lines.append(f"  {report.due_soon_count} due soon — monitor.")
            lines.append("")
            lines.append("This is an advisory draft. No case state has been changed.")

            draft_id = new_draft_id()
            save_draft(
                connection,
                id=draft_id,
                agent=DWA_AGENT,
                agent_version=agent_version,
                case_id=report.case_id,
                evidence_id=None,
                audit_seq=None,
                pointer_type="case",
                draft_kind="deadline_notification",
                content="\n".join(lines),
                actor_id=actor_id,
            )
            written.append(cp_db.get_draft(connection, draft_id))

        # Log a single interaction summarising the watch run.
        cp_db.log_interaction(
            connection,
            actor_id=actor_id,
            actor_role=DWA_AGENT_ROLE,
            agent=DWA_AGENT,
            agent_version=agent_version,
            query="deadline_watch_run",
            sources_cited=[
                {
                    "source": f"case:{r.case_id}",
                    "locator": f"overdue={r.overdue_count},due_soon={r.due_soon_count}",
                }
                for r in reports
                if r.overdue_count > 0 or r.due_soon_count > 0
            ],
            draft_output=f"{len(written)} deadline notification draft(s) written",
            human_edits=None,
            final_action="drafts_written",
            safety_flags=[],
            model_latency_ms=None,
            cost_cents=None,
        )
    return written