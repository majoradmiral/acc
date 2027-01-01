"""Versioned SQLite schema migrations.

Migrations are applied through ``PRAGMA user_version`` so an existing database
is upgraded in place instead of being silently left behind by
``CREATE TABLE IF NOT EXISTS``. Append new migrations; never edit old ones.
"""
from __future__ import annotations

import sqlite3

from app.control_plane.db import SCHEMA_CP


SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    flags_json TEXT NOT NULL,
    audit_json TEXT NOT NULL,
    deadlines_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    size INTEGER NOT NULL,
    uploaded_at TEXT NOT NULL,
    uploaded_by TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    tx_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    direction TEXT NOT NULL,
    description TEXT NOT NULL,
    source_evidence_id TEXT NOT NULL,
    source_page INTEGER,
    ocr_confidence REAL,
    human_verified INTEGER NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS integration_outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    adapter TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    emitted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS ocr_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    engine TEXT NOT NULL,
    status TEXT NOT NULL,
    full_text TEXT,
    masked_text TEXT,
    average_confidence REAL,
    below_threshold INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS complaints (
    case_id TEXT PRIMARY KEY,
    complainant_name TEXT NOT NULL,
    complainant_email TEXT NOT NULL,
    complainant_phone TEXT NOT NULL,
    respondent_advocate TEXT NOT NULL,
    respondent_firm TEXT NOT NULL,
    grounds_json TEXT NOT NULL,
    summary TEXT NOT NULL,
    remedy_requested TEXT NOT NULL,
    requested_amount TEXT,
    submitted_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS acc_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    order_type TEXT NOT NULL,
    rationale TEXT NOT NULL,
    issued_by TEXT NOT NULL,
    amount TEXT,
    issued_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS good_standing_certificates (
    number TEXT PRIMARY KEY,
    advocate_name TEXT NOT NULL,
    roll_number TEXT NOT NULL,
    issued_by TEXT NOT NULL,
    issued_at TEXT NOT NULL,
    status TEXT NOT NULL,
    valid_until TEXT
);

CREATE INDEX IF NOT EXISTS idx_evidence_case_id ON evidence(case_id);
CREATE INDEX IF NOT EXISTS idx_ledger_case_id ON ledger_entries(case_id);
CREATE INDEX IF NOT EXISTS idx_outbox_case_id ON integration_outbox(case_id);
CREATE INDEX IF NOT EXISTS idx_outbox_emitted ON integration_outbox(emitted);
CREATE INDEX IF NOT EXISTS idx_ocr_case_id ON ocr_jobs(case_id);
CREATE INDEX IF NOT EXISTS idx_orders_case_id ON acc_orders(case_id);
"""


SCHEMA_RIGHT_OF_REPLY = """
CREATE TABLE IF NOT EXISTS right_of_reply_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    actor_kind TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    due_at TEXT,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS right_of_reply_state (
    case_id TEXT PRIMARY KEY,
    served_at TEXT,
    due_at TEXT,
    status TEXT NOT NULL,
    extension_count INTEGER NOT NULL DEFAULT 0,
    reply_json TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS idx_ror_events_case_id
    ON right_of_reply_events(case_id);
"""


SCHEMA_JURISDICTION = """
CREATE TABLE IF NOT EXISTS jurisdiction_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    outcome TEXT NOT NULL,
    rationale TEXT NOT NULL,
    checked_by TEXT NOT NULL,
    checked_at TEXT NOT NULL,
    legal_basis TEXT NOT NULL,
    checks_json TEXT NOT NULL,
    referral_body TEXT,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS idx_jurisdiction_case_id
    ON jurisdiction_decisions(case_id);
"""


SCHEMA_CHARGE_SHEET = """
CREATE TABLE IF NOT EXISTS charge_sheet_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL,
    counts_json TEXT NOT NULL,
    prepared_by TEXT NOT NULL,
    prepared_at TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);
"""


SCHEMA_SANCTIONS = """
CREATE TABLE IF NOT EXISTS sanctions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    provision_label TEXT NOT NULL,
    summary TEXT NOT NULL,
    amount TEXT,
    duration_days INTEGER,
    imposed_by TEXT NOT NULL,
    imposed_at TEXT NOT NULL,
    ruling_reference TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS idx_sanctions_case_id ON sanctions(case_id);
"""


SCHEMA_ENFORCEMENT = """
CREATE TABLE IF NOT EXISTS recovery_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    action TEXT NOT NULL,
    action_label TEXT NOT NULL,
    amount_recovered TEXT NOT NULL,
    recovered_at TEXT NOT NULL,
    reference TEXT NOT NULL,
    recorded_by TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS contempt_referrals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    grounds TEXT NOT NULL,
    referred_to TEXT NOT NULL,
    referred_at TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS idx_recovery_case_id ON recovery_records(case_id);
CREATE INDEX IF NOT EXISTS idx_contempt_case_id ON contempt_referrals(case_id);
"""


SCHEMA_APPEAL = """
CREATE TABLE IF NOT EXISTS appeal_filings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL UNIQUE,
    filed_by TEXT NOT NULL,
    filed_by_kind TEXT NOT NULL,
    filed_at TEXT NOT NULL,
    grounds TEXT NOT NULL,
    case_number TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS appeal_stays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL UNIQUE,
    approved_by TEXT NOT NULL,
    approved_at TEXT NOT NULL,
    conditions TEXT NOT NULL,
    order_reference TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS appeal_outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL UNIQUE,
    outcome TEXT NOT NULL,
    outcome_label TEXT NOT NULL,
    decided_by TEXT NOT NULL,
    decided_at TEXT NOT NULL,
    ruling_reference TEXT NOT NULL,
    summary TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS idx_appeal_filing_case_id ON appeal_filings(case_id);
CREATE INDEX IF NOT EXISTS idx_appeal_stay_case_id ON appeal_stays(case_id);
CREATE INDEX IF NOT EXISTS idx_appeal_outcome_case_id ON appeal_outcomes(case_id);
"""


SCHEMA_INVESTIGATION = """
CREATE TABLE IF NOT EXISTS investigation_findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL UNIQUE,
    outcome TEXT NOT NULL,
    outcome_label TEXT NOT NULL,
    summary TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL,
    prepared_by TEXT NOT NULL,
    prepared_at TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS no_case_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL UNIQUE,
    rationale TEXT NOT NULL,
    grounds_json TEXT NOT NULL,
    decided_by TEXT NOT NULL,
    decided_at TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS idx_investigation_findings_case_id
    ON investigation_findings(case_id);
CREATE INDEX IF NOT EXISTS idx_no_case_decisions_case_id
    ON no_case_decisions(case_id);
"""


SCHEMA_ADR = """
CREATE TABLE IF NOT EXISTS adr_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    actor_kind TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    due_at TEXT,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS adr_state (
    case_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    mediator_json TEXT,
    terms_json TEXT,
    breach_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS idx_adr_events_case_id ON adr_events(case_id);
"""

SCHEMA_REGISTRY = """
CREATE TABLE IF NOT EXISTS registry_intakes (
    case_id TEXT PRIMARY KEY,
    channel TEXT NOT NULL,
    received_at TEXT NOT NULL,
    form_language TEXT NOT NULL,
    form_signed INTEGER NOT NULL,
    filed_on_behalf INTEGER NOT NULL,
    authorization_received INTEGER,
    documents_received_json TEXT NOT NULL,
    file_reference_number TEXT NOT NULL UNIQUE,
    tracking_number TEXT NOT NULL UNIQUE,
    physical_docket_location TEXT,
    received_by TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);
"""

SCHEMA_OPTIONAL_COMPLAINT_CONTACTS = """
ALTER TABLE complaints RENAME TO complaints_required_contacts;

CREATE TABLE complaints (
    case_id TEXT PRIMARY KEY,
    complainant_name TEXT NOT NULL,
    complainant_email TEXT,
    complainant_phone TEXT,
    respondent_advocate TEXT NOT NULL,
    respondent_firm TEXT NOT NULL,
    grounds_json TEXT NOT NULL,
    summary TEXT NOT NULL,
    remedy_requested TEXT NOT NULL,
    requested_amount TEXT,
    submitted_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

INSERT INTO complaints (
    case_id, complainant_name, complainant_email, complainant_phone,
    respondent_advocate, respondent_firm, grounds_json, summary,
    remedy_requested, requested_amount, submitted_at
)
SELECT
    case_id, complainant_name, complainant_email, complainant_phone,
    respondent_advocate, respondent_firm, grounds_json, summary,
    remedy_requested, requested_amount, submitted_at
FROM complaints_required_contacts;

DROP TABLE complaints_required_contacts;
"""

SCHEMA_REGISTRY_HELP_FORM = """
CREATE TABLE IF NOT EXISTS registry_help_forms (
    case_id TEXT PRIMARY KEY,
    form_json TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);
"""

SCHEMA_DIVISION_HANDOFFS = """
CREATE TABLE IF NOT EXISTS case_assignments (
    case_id TEXT PRIMARY KEY,
    division TEXT NOT NULL,
    officer TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE TABLE IF NOT EXISTS case_handoffs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    from_division TEXT NOT NULL,
    to_division TEXT NOT NULL,
    reason TEXT NOT NULL,
    requested_by TEXT NOT NULL,
    requested_at TEXT NOT NULL,
    accepted_by TEXT,
    accepted_at TEXT,
    rejected_by TEXT,
    rejected_at TEXT,
    status TEXT NOT NULL,
    rejection_reason TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(case_id) REFERENCES cases(id)
);

CREATE INDEX IF NOT EXISTS case_handoffs_pending_target_idx
    ON case_handoffs(to_division, requested_at)
    WHERE status = 'REQUESTED';

CREATE UNIQUE INDEX IF NOT EXISTS case_handoffs_one_pending_per_case_idx
    ON case_handoffs(case_id)
    WHERE status = 'REQUESTED';
"""

SCHEMA_OUTBOX_DELIVERY = """
ALTER TABLE integration_outbox
    ADD COLUMN delivery_status TEXT NOT NULL DEFAULT 'PENDING';
ALTER TABLE integration_outbox ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0;
ALTER TABLE integration_outbox ADD COLUMN last_error TEXT;
ALTER TABLE integration_outbox ADD COLUMN delivered_at TEXT;
ALTER TABLE integration_outbox ADD COLUMN next_attempt_at TEXT;
ALTER TABLE integration_outbox ADD COLUMN processing_started_at TEXT;

UPDATE integration_outbox
SET delivery_status = CASE WHEN emitted = 1 THEN 'DELIVERED' ELSE 'PENDING' END,
    delivered_at = CASE WHEN emitted = 1 THEN created_at ELSE NULL END;

CREATE INDEX IF NOT EXISTS integration_outbox_delivery_idx
    ON integration_outbox(delivery_status, next_attempt_at, id);
"""


SCHEMA_OCR_PRIVACY_METADATA = """
ALTER TABLE ocr_jobs ADD COLUMN masked_blocks_json TEXT;
ALTER TABLE ocr_jobs ADD COLUMN extracted_fields_json TEXT;
ALTER TABLE ocr_jobs ADD COLUMN redaction_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE ocr_jobs ADD COLUMN engine_version TEXT;
ALTER TABLE ocr_jobs ADD COLUMN quality_status TEXT;
ALTER TABLE ocr_jobs ADD COLUMN quality_message TEXT;
ALTER TABLE ocr_jobs ADD COLUMN deskew_angle REAL;

UPDATE integration_outbox
SET delivery_status = CASE WHEN emitted = 1 THEN 'DELIVERED' ELSE 'PENDING' END,
    delivered_at = CASE WHEN emitted = 1 THEN created_at ELSE NULL END;
"""


MIGRATIONS: tuple[str, ...] = (
    SCHEMA, SCHEMA_CP, SCHEMA_RIGHT_OF_REPLY, SCHEMA_JURISDICTION,
    SCHEMA_CHARGE_SHEET, SCHEMA_SANCTIONS, SCHEMA_ENFORCEMENT, SCHEMA_APPEAL,
    SCHEMA_INVESTIGATION, SCHEMA_ADR, SCHEMA_REGISTRY,
    SCHEMA_OPTIONAL_COMPLAINT_CONTACTS, SCHEMA_REGISTRY_HELP_FORM,
    SCHEMA_DIVISION_HANDOFFS, SCHEMA_OUTBOX_DELIVERY,
    SCHEMA_OCR_PRIVACY_METADATA,
)

SCHEMA_VERSION = len(MIGRATIONS)


def migrate(connection: sqlite3.Connection) -> None:
    """Apply all pending migrations, oldest first."""
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    for index, statement in enumerate(MIGRATIONS[version:], start=version):
        connection.executescript(statement)
        connection.execute(f"PRAGMA user_version = {index + 1}")
