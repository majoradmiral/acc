"""Evidence ingestion, listing, and best-effort OCR/PII orchestration."""
from __future__ import annotations

from pathlib import Path
import sqlite3

from app.db import load_case, save_ocr_job, transaction
from app.domain.evidence import ingest
from app.pipeline.ocr import OCRPipeline
from app.services.errors import ServiceError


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
        with transaction(connection):
            save_ocr_job(
                connection, case_id, item.id, result.engine, "done",
                result.full_text, result.masked_text, result.average_confidence,
                result.below_threshold,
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
        with transaction(connection):
            job_id = save_ocr_job(
                connection, case_id, evidence_id, result.engine, "done",
                result.full_text, result.masked_text, result.average_confidence,
                result.below_threshold,
            )
        return {
            "job_id": job_id,
            "engine": result.engine,
            "average_confidence": result.average_confidence,
            "below_threshold": result.below_threshold,
            "masked_text": result.masked_text,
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
    rows = connection.execute(
        "SELECT * FROM ocr_jobs WHERE case_id = ? ORDER BY id", (case_id,)
    ).fetchall()
    return [dict(row) for row in rows]
