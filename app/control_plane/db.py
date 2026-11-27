"""Control-plane persistence (Plane C).

Namespaced ``cp_*`` tables live in the same ``acc.db`` as the system of record
but hold no case facts — only charters, prompt/model metadata, interaction logs,
draft pointers and suspension state.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime

SCHEMA_CP = """
CREATE TABLE IF NOT EXISTS cp_charters (
    id TEXT PRIMARY KEY,
    agent TEXT NOT NULL,
    version TEXT NOT NULL,
    content TEXT NOT NULL,
    purpose TEXT,
    allowed_tools_json TEXT NOT NULL,
    forbidden_acts_json TEXT NOT NULL,
    escalation_path TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(agent, version)
);

CREATE TABLE IF NOT EXISTS cp_prompt_registry (
    id TEXT PRIMARY KEY,
    agent TEXT NOT NULL,
    version TEXT NOT NULL,
    prompt_hash TEXT NOT NULL,
    prompt_text TEXT NOT NULL,
    model_id TEXT NOT NULL,
    data_residency TEXT NOT NULL,
    approved_by TEXT,
    approved_at TEXT,
    eval_score REAL,
    eval_report_link TEXT,
    rollback_target TEXT,
    suspended INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    UNIQUE(agent, version)
);

CREATE TABLE IF NOT EXISTS cp_interaction_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    agent TEXT NOT NULL,
    agent_version TEXT NOT NULL,
    query TEXT NOT NULL,
    sources_cited_json TEXT NOT NULL,
    draft_output TEXT,
    human_edits TEXT,
    final_action TEXT,
    safety_flags_json TEXT NOT NULL,
    model_latency_ms INTEGER,
    cost_cents INTEGER,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cp_drafts (
    id TEXT PRIMARY KEY,
    agent TEXT NOT NULL,
    agent_version TEXT NOT NULL,
    case_id TEXT,
    evidence_id TEXT,
    audit_seq INTEGER,
    pointer_type TEXT NOT NULL,
    draft_kind TEXT NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    actor_id TEXT
);

CREATE TABLE IF NOT EXISTS cp_suspension (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent TEXT NOT NULL,
    agent_version TEXT NOT NULL,
    suspended INTEGER NOT NULL DEFAULT 0,
    reason TEXT,
    suspended_by TEXT,
    suspended_at TEXT,
    reactivated_at TEXT,
    UNIQUE(agent, agent_version)
);
"""


def init_control_plane(connection: sqlite3.Connection) -> None:
    """Create control-plane tables if they do not exist."""
    connection.executescript(SCHEMA_CP)
    connection.commit()


def now_iso() -> str:
    return datetime.utcnow().isoformat()


# --- charters -----------------------------------------------------------------

def save_charter(
    connection: sqlite3.Connection,
    *,
    id: str,
    agent: str,
    version: str,
    content: str,
    purpose: str | None,
    allowed_tools: list[str],
    forbidden_acts: list[str],
    escalation_path: str | None,
) -> None:
    connection.execute(
        """INSERT INTO cp_charters
           (id, agent, version, content, purpose, allowed_tools_json,
            forbidden_acts_json, escalation_path, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(agent, version) DO UPDATE SET
             content=excluded.content,
             purpose=excluded.purpose,
             allowed_tools_json=excluded.allowed_tools_json,
             forbidden_acts_json=excluded.forbidden_acts_json,
             escalation_path=excluded.escalation_path,
             updated_at=excluded.updated_at""",
        (
            id, agent, version, content, purpose,
            json.dumps(allowed_tools), json.dumps(forbidden_acts),
            escalation_path, now_iso(), now_iso(),
        ),
    )
    connection.commit()


def list_charters(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM cp_charters ORDER BY agent, version"
    ).fetchall()
    return [dict(row) for row in rows]


def get_charter(
    connection: sqlite3.Connection, agent: str, version: str
) -> dict | None:
    row = connection.execute(
        "SELECT * FROM cp_charters WHERE agent = ? AND version = ?",
        (agent, version),
    ).fetchone()
    return dict(row) if row is not None else None


# --- prompt / model registry --------------------------------------------------

def save_prompt_version(
    connection: sqlite3.Connection,
    *,
    id: str,
    agent: str,
    version: str,
    prompt_hash: str,
    prompt_text: str,
    model_id: str,
    data_residency: str,
    approved_by: str | None,
    eval_score: float | None,
    eval_report_link: str | None,
    rollback_target: str | None,
) -> None:
    connection.execute(
        """INSERT INTO cp_prompt_registry
           (id, agent, version, prompt_hash, prompt_text, model_id,
            data_residency, approved_by, approved_at, eval_score,
            eval_report_link, rollback_target, suspended, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)""",
        (
            id, agent, version, prompt_hash, prompt_text, model_id,
            data_residency, approved_by, now_iso() if approved_by else None,
            eval_score, eval_report_link, rollback_target, now_iso(),
        ),
    )
    connection.commit()


def list_prompt_versions(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM cp_prompt_registry ORDER BY agent, version"
    ).fetchall()
    return [dict(row) for row in rows]


def get_prompt_version(
    connection: sqlite3.Connection, agent: str, version: str
) -> dict | None:
    row = connection.execute(
        "SELECT * FROM cp_prompt_registry WHERE agent = ? AND version = ?",
        (agent, version),
    ).fetchone()
    return dict(row) if row is not None else None


def approve_prompt_version(
    connection: sqlite3.Connection, agent: str, version: str, approved_by: str
) -> bool:
    cursor = connection.execute(
        """UPDATE cp_prompt_registry
           SET approved_by = ?, approved_at = ?
           WHERE agent = ? AND version = ?""",
        (approved_by, now_iso(), agent, version),
    )
    connection.commit()
    return cursor.rowcount > 0


def suspend_prompt_version(
    connection: sqlite3.Connection, agent: str, version: str, suspended: bool = True
) -> bool:
    cursor = connection.execute(
        "UPDATE cp_prompt_registry SET suspended = ? WHERE agent = ? AND version = ?",
        (int(suspended), agent, version),
    )
    connection.commit()
    return cursor.rowcount > 0


# --- interaction log ----------------------------------------------------------

def log_interaction(
    connection: sqlite3.Connection,
    *,
    actor_id: str,
    actor_role: str,
    agent: str,
    agent_version: str,
    query: str,
    sources_cited: list[dict],
    draft_output: str | None,
    human_edits: str | None,
    final_action: str | None,
    safety_flags: list[str],
    model_latency_ms: int | None,
    cost_cents: int | None,
) -> int:
    cursor = connection.execute(
        """INSERT INTO cp_interaction_log
           (timestamp, actor_id, actor_role, agent, agent_version, query,
            sources_cited_json, draft_output, human_edits, final_action,
            safety_flags_json, model_latency_ms, cost_cents, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            now_iso(), actor_id, actor_role, agent, agent_version, query,
            json.dumps(sources_cited), draft_output, human_edits, final_action,
            json.dumps(safety_flags), model_latency_ms, cost_cents, now_iso(),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def list_interaction_logs(
    connection: sqlite3.Connection, limit: int = 100
) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM cp_interaction_log ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(row) for row in rows]


# --- drafts -------------------------------------------------------------------

def save_draft(
    connection: sqlite3.Connection,
    *,
    id: str,
    agent: str,
    agent_version: str,
    case_id: str | None,
    evidence_id: str | None,
    audit_seq: int | None,
    pointer_type: str,
    draft_kind: str,
    content: str,
    actor_id: str | None,
) -> None:
    connection.execute(
        """INSERT INTO cp_drafts
           (id, agent, agent_version, case_id, evidence_id, audit_seq,
            pointer_type, draft_kind, content, status, created_at, updated_at,
            actor_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)""",
        (
            id, agent, agent_version, case_id, evidence_id, audit_seq,
            pointer_type, draft_kind, content, now_iso(), now_iso(), actor_id,
        ),
    )
    connection.commit()


def list_drafts(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM cp_drafts ORDER BY created_at DESC"
    ).fetchall()
    return [dict(row) for row in rows]


def get_draft(connection: sqlite3.Connection, draft_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM cp_drafts WHERE id = ?", (draft_id,)
    ).fetchone()
    return dict(row) if row is not None else None


def update_draft_status(
    connection: sqlite3.Connection, draft_id: str, status: str
) -> bool:
    cursor = connection.execute(
        """UPDATE cp_drafts
           SET status = ?, updated_at = ?
           WHERE id = ?""",
        (status, now_iso(), draft_id),
    )
    connection.commit()
    return cursor.rowcount > 0


# --- suspension ---------------------------------------------------------------

def set_suspension(
    connection: sqlite3.Connection,
    *,
    agent: str,
    agent_version: str,
    suspended: bool,
    reason: str | None,
    suspended_by: str | None,
) -> None:
    now = now_iso()
    row = connection.execute(
        "SELECT id FROM cp_suspension WHERE agent = ? AND agent_version = ?",
        (agent, agent_version),
    ).fetchone()
    if row is None:
        connection.execute(
            """INSERT INTO cp_suspension
               (agent, agent_version, suspended, reason, suspended_by,
                suspended_at, reactivated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                agent, agent_version, int(suspended), reason, suspended_by,
                now if suspended else None, None if suspended else now,
            ),
        )
    else:
        connection.execute(
            """UPDATE cp_suspension
               SET suspended = ?, reason = ?, suspended_by = ?,
                   suspended_at = CASE WHEN ? THEN suspended_at ELSE ? END,
                   reactivated_at = CASE WHEN ? THEN ? ELSE reactivated_at END
               WHERE agent = ? AND agent_version = ?""",
            (
                int(suspended), reason, suspended_by,
                suspended, now,
                suspended, now if suspended else None,
                agent, agent_version,
            ),
        )
    connection.commit()


def get_suspension(
    connection: sqlite3.Connection, agent: str, agent_version: str
) -> dict | None:
    row = connection.execute(
        "SELECT * FROM cp_suspension WHERE agent = ? AND agent_version = ?",
        (agent, agent_version),
    ).fetchone()
    return dict(row) if row is not None else None


def is_suspended(connection: sqlite3.Connection, agent: str, agent_version: str) -> bool:
    row = get_suspension(connection, agent, agent_version)
    return bool(row and row["suspended"])



