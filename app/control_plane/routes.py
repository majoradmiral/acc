"""Control-plane API routes (Plane C).

Mounted by the main FastAPI app under ``/control-plane``. These endpoints manage
agent charters, prompt/model versions, interaction logs, drafts (pointers only)
and suspension switches. They never mutate the system of record.
"""
from __future__ import annotations

import os

from fastapi import APIRouter, HTTPException, Path, Query
from pydantic import BaseModel
from uuid import uuid4

from app.control_plane import accessibility, audit_log, drafts, registry, suspension
from app.control_plane.accessibility import AccessibilityReportError
from app.control_plane.tool_broker import ToolBrokerError, check, is_allowed
from app.db import connect

router = APIRouter(prefix="/control-plane", tags=["control-plane"])


def _conn():
    """Use the configured database (same setting as the main API)."""
    return connect(os.getenv("ACC_DATABASE", "acc.db"))


# --------------------------------------------------------------------------- #
# Charters
# --------------------------------------------------------------------------- #
class CharterIn(BaseModel):
    id: str
    agent: str
    version: str
    content: str
    purpose: str | None = None
    allowed_tools: list[str] = []
    forbidden_acts: list[str] = []
    escalation_path: str | None = None


@router.post("/charters", status_code=201)
def create_charter(body: CharterIn):
    connection = _conn()
    try:
        existing = registry.get_charter(connection, body.agent, body.version)
        if existing is not None:
            raise HTTPException(status_code=409, detail="charter already exists")
        return registry.register_charter(
            connection,
            id=body.id,
            agent=body.agent,
            version=body.version,
            content=body.content,
            purpose=body.purpose,
            allowed_tools=body.allowed_tools,
            forbidden_acts=body.forbidden_acts,
            escalation_path=body.escalation_path,
        )
    finally:
        connection.close()


@router.get("/charters")
def list_charters():
    connection = _conn()
    try:
        return registry.list_charters(connection)
    finally:
        connection.close()


@router.get("/charters/{agent}/{version}")
def get_charter(agent: str = Path(...), version: str = Path(...)):
    connection = _conn()
    try:
        row = registry.get_charter(connection, agent, version)
        if row is None:
            raise HTTPException(status_code=404, detail="charter not found")
        return row
    finally:
        connection.close()


# --------------------------------------------------------------------------- #
# Prompt / model registry
# --------------------------------------------------------------------------- #
class PromptVersionIn(BaseModel):
    id: str
    agent: str
    version: str
    prompt_hash: str
    prompt_text: str
    model_id: str
    data_residency: str
    approved_by: str | None = None
    eval_score: float | None = None
    eval_report_link: str | None = None
    rollback_target: str | None = None


@router.post("/prompt-versions", status_code=201)
def create_prompt_version(body: PromptVersionIn):
    connection = _conn()
    try:
        existing = registry.get_prompt_version(connection, body.agent, body.version)
        if existing is not None:
            raise HTTPException(status_code=409, detail="prompt version already exists")
        return registry.register_prompt_version(
            connection,
            id=body.id,
            agent=body.agent,
            version=body.version,
            prompt_hash=body.prompt_hash,
            prompt_text=body.prompt_text,
            model_id=body.model_id,
            data_residency=body.data_residency,
            approved_by=body.approved_by,
            eval_score=body.eval_score,
            eval_report_link=body.eval_report_link,
            rollback_target=body.rollback_target,
        )
    finally:
        connection.close()


@router.get("/prompt-versions")
def list_prompt_versions():
    connection = _conn()
    try:
        return registry.list_prompt_versions(connection)
    finally:
        connection.close()


@router.get("/prompt-versions/{agent}/{version}")
def get_prompt_version(agent: str = Path(...), version: str = Path(...)):
    connection = _conn()
    try:
        row = registry.get_prompt_version(connection, agent, version)
        if row is None:
            raise HTTPException(status_code=404, detail="prompt version not found")
        return row
    finally:
        connection.close()


@router.post("/prompt-versions/{agent}/{version}/approve")
def approve_prompt_version(
    agent: str = Path(...), version: str = Path(...), approved_by: str = Query(...)
):
    connection = _conn()
    try:
        ok = registry.approve_prompt_version(connection, agent, version, approved_by)
        if not ok:
            raise HTTPException(status_code=404, detail="prompt version not found")
        return {"approved": True, "agent": agent, "version": version, "approved_by": approved_by}
    finally:
        connection.close()


@router.post("/prompt-versions/{agent}/{version}/suspend")
def suspend_prompt_version(
    agent: str = Path(...), version: str = Path(...), suspended: bool = Query(True)
):
    connection = _conn()
    try:
        ok = registry.suspend_prompt_version(connection, agent, version, suspended)
        if not ok:
            raise HTTPException(status_code=404, detail="prompt version not found")
        return {"suspended": suspended, "agent": agent, "version": version}
    finally:
        connection.close()



# --------------------------------------------------------------------------- #
# Interaction log
# --------------------------------------------------------------------------- #
class InteractionIn(BaseModel):
    actor_id: str
    actor_role: str
    agent: str
    agent_version: str
    query: str
    sources_cited: list[dict]
    draft_output: str | None = None
    human_edits: str | None = None
    final_action: str | None = None
    safety_flags: list[str] = []
    model_latency_ms: int | None = None
    cost_cents: int | None = None


@router.post("/interactions", status_code=201)
def log_interaction(body: InteractionIn):
    connection = _conn()
    try:
        job_id = audit_log.log_interaction(
            connection,
            actor_id=body.actor_id,
            actor_role=body.actor_role,
            agent=body.agent,
            agent_version=body.agent_version,
            query=body.query,
            sources_cited=body.sources_cited,
            draft_output=body.draft_output,
            human_edits=body.human_edits,
            final_action=body.final_action,
            safety_flags=body.safety_flags,
            model_latency_ms=body.model_latency_ms,
            cost_cents=body.cost_cents,
        )
        return {"id": job_id}
    finally:
        connection.close()


@router.get("/interactions")
def list_interactions(limit: int = Query(100, ge=1, le=1000)):
    connection = _conn()
    try:
        return audit_log.list_interaction_logs(connection, limit=limit)
    finally:
        connection.close()



# --------------------------------------------------------------------------- #
# Drafts (pointers only)
# --------------------------------------------------------------------------- #
class DraftIn(BaseModel):
    id: str | None = None
    agent: str
    agent_version: str
    case_id: str | None = None
    evidence_id: str | None = None
    audit_seq: int | None = None
    pointer_type: str
    draft_kind: str
    content: str
    actor_id: str | None = None


@router.post("/drafts", status_code=201)
def create_draft(body: DraftIn):
    connection = _conn()
    try:
        return drafts.save_draft(
            connection,
            id=body.id,
            agent=body.agent,
            agent_version=body.agent_version,
            case_id=body.case_id,
            evidence_id=body.evidence_id,
            audit_seq=body.audit_seq,
            pointer_type=body.pointer_type,
            draft_kind=body.draft_kind,
            content=body.content,
            actor_id=body.actor_id,
        )
    finally:
        connection.close()


@router.get("/drafts")
def list_drafts():
    connection = _conn()
    try:
        return drafts.list_drafts(connection)
    finally:
        connection.close()


@router.get("/drafts/{draft_id}")
def get_draft(draft_id: str = Path(...)):
    connection = _conn()
    try:
        row = drafts.get_draft(connection, draft_id)
        if row is None:
            raise HTTPException(status_code=404, detail="draft not found")
        return row
    finally:
        connection.close()


@router.patch("/drafts/{draft_id}/status")
def update_draft_status(draft_id: str = Path(...), status: str = Query(...)):
    connection = _conn()
    try:
        ok = drafts.update_draft_status(connection, draft_id, status)
        if not ok:
            raise HTTPException(status_code=404, detail="draft not found")
        return {"id": draft_id, "status": status}
    finally:
        connection.close()


# --------------------------------------------------------------------------- #
# Suspension
# --------------------------------------------------------------------------- #
class SuspensionIn(BaseModel):
    agent: str
    agent_version: str
    reason: str
    suspended_by: str


@router.post("/suspension", status_code=201)
def set_suspension(body: SuspensionIn):
    connection = _conn()
    try:
        try:
            return suspension.suspend_agent(
                connection,
                agent=body.agent,
                agent_version=body.agent_version,
                reason=body.reason,
                suspended_by=body.suspended_by,
            )
        except suspension.SuspensionError as exc:
            raise HTTPException(status_code=409, detail=str(exc))
    finally:
        connection.close()


@router.post("/suspension/reactivate")
def reactivate_suspension(body: SuspensionIn):
    connection = _conn()
    try:
        try:
            return suspension.reactivate_agent(
                connection,
                agent=body.agent,
                agent_version=body.agent_version,
                reason=body.reason,
                reactivated_by=body.suspended_by,
            )
        except suspension.SuspensionError as exc:
            raise HTTPException(status_code=409, detail=str(exc))
    finally:
        connection.close()


@router.get("/suspension")
def list_suspensions():
    connection = _conn()
    try:
        return suspension.list_suspensions(connection)
    finally:
        connection.close()


@router.get("/suspension/{agent}/{version}")
def get_suspension(agent: str = Path(...), version: str = Path(...)):
    connection = _conn()
    try:
        row = suspension.get_suspension(connection, agent, version)
        if row is None:
            raise HTTPException(status_code=404, detail="suspension record not found")
        return row
    finally:
        connection.close()



# --------------------------------------------------------------------------- #
# Tool broker check (utility for agents)
# --------------------------------------------------------------------------- #
class ToolCheckIn(BaseModel):
    agent: str
    tool: str
    human_confirmed: bool = False


@router.post("/tool-check")
def tool_check(body: ToolCheckIn):
    try:
        check(body.agent, body.tool, human_confirmed=body.human_confirmed)
        return {"allowed": True, "agent": body.agent, "tool": body.tool}
    except ToolBrokerError as exc:
        return {"allowed": False, "agent": body.agent, "tool": body.tool, "reason": str(exc)}


@router.get("/tool-allowlist/{agent}")
def tool_allowlist(agent: str = Path(...)):
    from app.control_plane.tool_broker import AGENT_TOOL_ALLOWLIST

    allowed = sorted(AGENT_TOOL_ALLOWLIST.get(agent, set()))
    return {"agent": agent, "allowed_tools": allowed}


# --------------------------------------------------------------------------- #
# Accessibility Review Agent (advisory, Plane C only)
# --------------------------------------------------------------------------- #
class AccessibilityReportIn(BaseModel):
    actor_id: str
    actor_role: str
    findings: list[dict]
    tool_results: list[dict] = []
    agent_version: str = accessibility.ARA_VERSION


@router.post("/accessibility/report", status_code=201)
def create_accessibility_report(body: AccessibilityReportIn):
    connection = _conn()
    try:
        return accessibility.record_report(
            connection,
            actor_id=body.actor_id,
            actor_role=body.actor_role,
            findings=body.findings,
            tool_results=body.tool_results,
            agent_version=body.agent_version,
        )
    except AccessibilityReportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        connection.close()

