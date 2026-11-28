"""Accessibility statement, CSS support and Accessibility Review Agent checks."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_accessibility_statement_covers_required_topics():
    path = ROOT / "ACCESSIBILITY.md"
    assert path.exists(), "ACCESSIBILITY.md is missing"
    text = path.read_text(encoding="utf-8").lower()

    required = (
        "accessibility statement",
        "scope",
        "wcag 2.2 aa",
        "to confirm",
        "accessibility review agent",
        "test:a11y",
        "known limitations",
        "contact",
    )
    for topic in required:
        assert topic in text, f"ACCESSIBILITY.md is missing: {topic}"


def test_styles_include_focus_target_and_reduced_motion_support():
    css = (ROOT / "web" / "src" / "styles.css").read_text(encoding="utf-8")
    assert ":focus-visible" in css
    assert "min-height: 44px" in css
    assert "prefers-reduced-motion" in css


def test_accessibility_review_agent_is_registered_and_advisory():
    from app.control_plane.tool_broker import (
        AGENT_TOOL_ALLOWLIST,
        ToolBrokerError,
        check,
        is_allowed,
        role_for_agent,
    )

    allowed = AGENT_TOOL_ALLOWLIST.get("ARA")
    assert allowed is not None, "ARA is not registered in the control-plane tool broker"
    assert "a11y:scan" in allowed
    assert "a11y:report" in allowed
    assert "POST /cases/{id}/transitions" not in allowed
    assert "POST /cases/{id}/orders" not in allowed
    assert not is_allowed("ARA", "POST /complaints/intake")

    check("ARA", "a11y:scan")
    try:
        check("ARA", "POST /cases/{id}/transitions")
    except ToolBrokerError:
        pass
    else:
        raise AssertionError("ARA was allowed to mutate case state")

    assert role_for_agent("ARA") is None


def test_accessibility_review_agent_charter_exists():
    charter = ROOT / "agents" / "accessibility-review-agent.md"
    assert charter.exists(), "ARA charter is missing"
    text = charter.read_text(encoding="utf-8").lower()
    assert "advisory only" in text
    assert "plane c" in text
    assert "never" in text
    assert "axe" in text

    agent_readme = (ROOT / "agents" / "README.md").read_text(encoding="utf-8")
    assert "Accessibility Review Agent (ARA)" in agent_readme


def test_ara_report_writes_only_a_plane_c_draft_and_interaction(database_path):
    from app.control_plane.accessibility import record_report
    from app.control_plane.drafts import list_drafts
    from app.db import connect

    findings = [
        {
            "rule": "label",
            "severity": "serious",
            "location": "web/src/main.tsx:467",
            "recommendation": "Associate the file input with a visible label.",
            "citations": [{"source": "axe:label", "locator": "web/src/main.tsx:467"}],
        }
    ]
    connection = connect(database_path)
    try:
        result = record_report(
            connection,
            actor_id="officer-1",
            actor_role="INVESTIGATOR",
            findings=findings,
            tool_results=[{"tool": "a11y:scan", "violations": 1}],
        )
        drafts = list_drafts(connection)
        interactions = connection.execute(
            "SELECT agent, actor_id, safety_flags_json FROM cp_interaction_log ORDER BY id"
        ).fetchall()
    finally:
        connection.close()

    assert result["agent"] == "ARA"
    assert result["case_id"] is None
    assert len(drafts) == 1
    assert drafts[0]["agent"] == "ARA"
    assert drafts[0]["pointer_type"] == "accessibility_report"
    assert len(interactions) == 1
    assert interactions[0]["agent"] == "ARA"
    assert "advisory_only" in interactions[0]["safety_flags_json"]


def test_accessibility_report_route_is_available(client):
    response = client.post(
        "/control-plane/accessibility/report",
        json={
            "actor_id": "officer-1",
            "actor_role": "INVESTIGATOR",
            "findings": [
                {
                    "rule": "heading-order",
                    "severity": "moderate",
                    "location": "web/src/main.tsx:406",
                    "recommendation": "Use one h1 before the case-list heading.",
                    "citations": [{"source": "axe:heading-order", "locator": "web/src/main.tsx:406"}],
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["agent"] == "ARA"
    assert data["case_id"] is None

    drafts = client.get("/control-plane/drafts").json()
    assert any(item["id"] == data["draft_id"] for item in drafts)
