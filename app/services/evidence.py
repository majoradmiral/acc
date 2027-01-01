"""Evidence ingestion, listing, and best-effort OCR/PII orchestration."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sqlite3

from app.db import (
    load_case,
    ocr_jobs_for_case,
    save_case,
    save_ocr_job,
    transaction,
)
from app.domain.audit import append_audit_event
from app.domain.evidence import ingest
from app.pipeline.ocr import OCRPipeline
from app.services.errors import ServiceError


def _masked_metadata(result) -> tuple[str, str, int]:
    masked_blocks = [
        {
            "masked_text": block.masked_text,
            "block_type": block.block_type,
            "bbox": block.bbox.model_dump(),
            "confidence": block.confidence,
            "requires_review": block.requires_review,
        }
        for block in result.blocks
    ]
    return (
        json.dumps(masked_blocks),
        json.dumps(result.extracted_fields),
        len(result.findings),
    )


def upload_evidence(
    connection: sqlite3.Connection,
    case_id: str,
    evidence_id: str,
    uploaded_by: str,
    filename: str,
    data: bytes,
) -> dict:
    item = ingest(evidence_id, filename, data, uploaded_by)
    evidence_dir = Path("uploads") / case_id
    with transaction(connection):
        if load_case(connection, case_id) is None:
            raise ServiceError(404, "case not found")
        evidence_dir.mkdir(parents=True, exist_ok=True)
        (evidence_dir / item.sha256).write_bytes(data)
        connection.execute(
            """INSERT INTO evidence
               (id, case_id, filename, sha256, size, uploaded_at, uploaded_by)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (item.id, case_id, item.filename, item.sha256, item.size,
             item.uploaded_at, item.uploaded_by),
        )
    # Best-effort OCR + PII masking: never fails an evidence upload.
    try:
        evidence_path = evidence_dir / item.sha256
        result = OCRPipeline().run(evidence_path.read_bytes(), item.filename)
        masked_blocks_json, extracted_fields_json, redaction_count = (
            _masked_metadata(result)
        )
        with transaction(connection):
            save_ocr_job(
                connection, case_id, item.id, result.engine, "done",
                None, result.masked_text, result.average_confidence,
                result.below_threshold,
                masked_blocks_json,
                extracted_fields_json,
                redaction_count,
                "ocr-pipeline-v1",
                result.quality_status,
                result.quality_message,
                result.deskew_angle,
            )
    except Exception:  # noqa: BLE001 - OCR must not break evidence upload
        pass
    return {"id": item.id, "sha256": item.sha256, "size": item.size}


def list_evidence(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    if load_case(connection, case_id) is None:
        raise ServiceError(404, "case not found")
    rows = connection.execute(
        "SELECT * FROM evidence WHERE case_id = ? ORDER BY uploaded_at",
        (case_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def run_ocr(connection: sqlite3.Connection, case_id: str, evidence_id: str) -> dict:
    """Run OCR + PII masking on an already-uploaded evidence file."""
    if load_case(connection, case_id) is None:
        raise ServiceError(404, "case not found")
    row = connection.execute(
        "SELECT filename, sha256 FROM evidence WHERE id = ? AND case_id = ?",
        (evidence_id, case_id),
    ).fetchone()
    if row is None:
        raise ServiceError(404, "evidence not found")
    evidence_path = Path("uploads") / case_id / row["sha256"]
    if not evidence_path.exists():
        raise ServiceError(404, "evidence file not found")
    data = evidence_path.read_bytes()
    try:
        result = OCRPipeline().run(data, row["filename"])
        masked_blocks_json, extracted_fields_json, redaction_count = (
            _masked_metadata(result)
        )
        with transaction(connection):
            job_id = save_ocr_job(
                connection, case_id, evidence_id, result.engine, "done",
                None, result.masked_text, result.average_confidence,
                result.below_threshold,
                masked_blocks_json,
                extracted_fields_json,
                redaction_count,
                "ocr-pipeline-v1",
                result.quality_status,
                result.quality_message,
                result.deskew_angle,
            )
        return {
            "job_id": job_id,
            "engine": result.engine,
            "average_confidence": result.average_confidence,
            "below_threshold": result.below_threshold,
            "masked_text": result.masked_text,
            "masked_blocks": json.loads(masked_blocks_json),
            "extracted_fields": result.extracted_fields,
            "redaction_count": redaction_count,
            "quality_status": result.quality_status,
            "quality_message": result.quality_message,
            "deskew_angle": result.deskew_angle,
            "findings": [
                {"entity_type": f.entity_type, "start": f.start, "end": f.end,
                 "replacement": f.replacement}
                for f in result.findings
            ],
        }
    except Exception as exc:  # noqa: BLE001
        with transaction(connection):
            job_id = save_ocr_job(
                connection, case_id, evidence_id, "demo", "failed",
                None, None, None, False,
            )
        return {"job_id": job_id, "engine": "demo", "status": "failed",
                "error": str(exc)}


def list_ocr_jobs(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    if load_case(connection, case_id) is None:
        raise ServiceError(404, "case not found")
    return ocr_jobs_for_case(connection, case_id)


def verify_evidence(
    connection: sqlite3.Connection, case_id: str, evidence_id: str
) -> dict:
    """Recompute SHA-256 from stored bytes and compare to recorded hash."""
    with transaction(connection):
        case = load_case(connection, case_id)
        if case is None:
            raise ServiceError(404, "case not found")
        row = connection.execute(
            "SELECT id, sha256, filename FROM evidence WHERE case_id = ? AND id = ?",
            (case_id, evidence_id),
        ).fetchone()
        if row is None:
            raise ServiceError(404, "evidence not found")
        evidence_path = Path("uploads") / case_id / row["sha256"]
        if not evidence_path.exists():
            actual_sha256 = None
            verified = False
        else:
            actual_sha256 = hashlib.sha256(evidence_path.read_bytes()).hexdigest()
            verified = actual_sha256 == row["sha256"]
        append_audit_event(
            case,
            action="evidence_verified",
            actor_id="system",
            actor_role="SYSTEM",
            details={
                "evidence_id": row["id"],
                "sha256": row["sha256"],
                "actual_sha256": actual_sha256,
                "verified": verified,
            },
        )
        save_case(connection, case)
    return {
        "case_id": case_id,
        "evidence_id": row["id"],
        "filename": row["filename"],
        "sha256": row["sha256"],
        "actual_sha256": actual_sha256,
        "verified": verified,
    }
