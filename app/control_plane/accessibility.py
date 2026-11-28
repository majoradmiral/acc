"""Accessibility Review Agent (ARA) reporting service — Plane C only.

ARA consumes read-only accessibility tool output and writes an advisory draft
plus an interaction log. It never changes a case, emits an outbox event or
holds a statutory role.
"""
from __future__ import annotations

import json

from app.control_plane import audit_log, drafts
from app.control_plane.tool_broker import check

ARA_AGENT = "ARA"
ARA_VERSION = "accessibility-review-v1"  # Agent version, not a statutory value.
DRAFT_POINTER_TYPE = "accessibility_report"
DRAFT_KIND = "accessibility_findings"
REQUIRED_FINDING_FIELDS = ("rule", "severity", "location", "recommendation", "citations")


class AccessibilityReportError(ValueError):
    """Raised when an ARA report is incomplete or malformed."""


def _validate_findings(findings: list[dict]) -> None:
    if not findings:
        raise AccessibilityReportError("at least one finding is required")
    for index, finding in enumerate(findings, start=1):
        if not isinstance(finding, dict):
            raise AccessibilityReportError(f"finding {index} must be an object")
        for field in REQUIRED_FINDING_FIELDS:
            if field not in finding:
                raise AccessibilityReportError(f"finding {index} is missing {field}")
        if not isinstance(finding["citations"], list) or not finding["citations"]:
            raise AccessibilityReportError(f"finding {index} needs at least one citation")


def record_report(
    connection,
    *,
    actor_id: str,
    actor_role: str,
    findings: list[dict],
    tool_results: list[dict] | None = None,
    agent_version: str = ARA_VERSION,
) -> dict:
    """Record an ARA report as a draft and an interaction log entry."""
    check(ARA_AGENT, "a11y:report")
    _validate_findings(findings)

    report = {
        "agent": ARA_AGENT,
        "agent_version": agent_version,
        "tool_results": tool_results or [],
        "findings": findings,
        "draft": True,
        "human_action_required": "Review findings and approve any code changes.",
        "safety_flags": ["advisory_only"],
    }
    sources_cited = [
        citation
        for finding in findings
        for citation in finding["citations"]
    ]

    draft = drafts.save_draft(
        connection,
        agent=ARA_AGENT,
        agent_version=agent_version,
        case_id=None,
        evidence_id=None,
        audit_seq=None,
        pointer_type=DRAFT_POINTER_TYPE,
        draft_kind=DRAFT_KIND,
        content=json.dumps(report, sort_keys=True),
        actor_id=actor_id,
    )
    interaction_id = audit_log.log_interaction(
        connection,
        actor_id=actor_id,
        actor_role=actor_role,
        agent=ARA_AGENT,
        agent_version=agent_version,
        query="Run ARA accessibility review",
        sources_cited=sources_cited,
        draft_output=draft["id"],
        final_action="draft_only",
        safety_flags=["advisory_only"],
        cost_cents=0,
    )
    return {
        "agent": ARA_AGENT,
        "agent_version": agent_version,
        "draft_id": draft["id"],
        "interaction_id": interaction_id,
        "pointer_type": DRAFT_POINTER_TYPE,
        "case_id": None,
    }
