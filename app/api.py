"""FastAPI REST service wrapping the deterministic case and evidence engines."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.adapters import ECitizenAdapter, JudiciaryCTSAdapter, LSKAdvocatesRollAdapter, OAGRegistryAdapter
from app.db import (
    add_ledger_entry,
    connect,
    ledger_entries,
    load_case,
    ocr_jobs_for_case,
    save_case,
    save_ocr_job,
    verify_ledger_entry,
)
from app.evidence import ingest, verify
from app.ledger import Direction, Entry, reconcile
from app.ocr_pipeline import OCRPipeline
from app.seed import seed_benchmark_cases
from app.state_machine import Case, Role, State, TransitionError


DATABASE = os.getenv("ACC_DATABASE", "acc.db")
connection = connect(DATABASE)

@asynccontextmanager
async def lifespan(_: FastAPI):
    seed_benchmark_cases(connection)
    yield


app = FastAPI(title="ACC Workbench", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class TransitionRequest(BaseModel):
    action: str
    actor_id: str
    actor_role: Role


class GuardRequest(BaseModel):
    guard: str


class LedgerEntryRequest(BaseModel):
    tx_date: date
    amount: Decimal
    direction: Direction
    description: str
    source_evidence_id: str
    source_page: int | None = None
    ocr_confidence: float | None = None
    human_verified: bool = False


@app.post("/cases")
def create_case(case_id: str = Query(..., min_length=1)) -> dict:
    if load_case(connection, case_id):
        raise HTTPException(status_code=409, detail="case already exists")
    case = Case(case_id)
    save_case(connection, case)
    return {"id": case.id, "state": case.state.value, "flags": sorted(case.flags)}


# Week 1 API names retained alongside the shorter /cases routes.
@app.post("/complaints")
def create_complaint(case_id: str = Query(..., min_length=1)) -> dict:
    return create_case(case_id)


@app.get("/complaints/{case_id}")
def get_complaint(case_id: str) -> dict:
    return get_case(case_id)


@app.get("/cases/{case_id}")
def get_case(case_id: str) -> dict:
    case = load_case(connection, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="case not found")
    return {
        "id": case.id,
        "state": case.state.value,
        "flags": sorted(case.flags),
        "audit": case.audit,
        "deadlines": {key: value.isoformat() for key, value in case.deadlines.items()},
    }


@app.post("/cases/{case_id}/guards")
def add_guard(case_id: str, body: GuardRequest) -> dict:
    case = load_case(connection, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="case not found")
    case.flags.add(body.guard)
    save_case(connection, case)
    return {"id": case.id, "flags": sorted(case.flags)}


@app.post("/cases/{case_id}/transitions")
def apply_transition(case_id: str, body: TransitionRequest) -> dict:
    case = load_case(connection, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="case not found")
    try:
        state = case.apply(body.action, body.actor_id, body.actor_role)
    except TransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    save_case(connection, case)
    return {"id": case.id, "state": state.value, "audit": case.audit[-1]}


@app.get("/cases/{case_id}/ledger")
def get_ledger(case_id: str) -> dict:
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    result = reconcile(ledger_entries(connection, case_id))
    return {
        "received": str(result["received"]),
        "accounted": str(result["accounted"]),
        "unaccounted_gap": str(result["unaccounted_gap"]),
        "complete": result["complete"],
        "needs_human_review": result["needs_human_review"],
        "status": result["status"],
        "pending_review": [
            {"source_evidence_id": entry.source_evidence_id, "amount": str(entry.amount)}
            for entry in result["pending_review"]
        ],
    }


@app.post("/cases/{case_id}/ledger")
def add_entry(case_id: str, body: LedgerEntryRequest) -> dict:
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    entry = Entry(**body.model_dump())
    add_ledger_entry(connection, case_id, entry)
    return {"added": True, "source_evidence_id": entry.source_evidence_id}


@app.post("/complaints/{case_id}/ledger")
def add_complaint_entry(case_id: str, body: LedgerEntryRequest) -> dict:
    return add_entry(case_id, body)


@app.post("/ledger/{entry_id}/verify")
def verify_entry(entry_id: str, case_id: str, verified_by: str) -> dict:
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    changed = verify_ledger_entry(connection, case_id, entry_id, True)
    if not changed:
        raise HTTPException(status_code=404, detail="ledger entry not found")
    connection.execute(
        "UPDATE cases SET audit_json = audit_json WHERE id = ?", (case_id,)
    )
    connection.commit()
    return {
        "verified": changed,
        "source_evidence_id": entry_id,
        "verified_by": verified_by,
    }


@app.get("/complaints/{case_id}/reconcile")
def reconcile_complaint(case_id: str) -> dict:
    return get_ledger(case_id)


@app.post("/complaints/{case_id}/transition")
def transition_complaint(case_id: str, body: TransitionRequest) -> dict:
    return apply_transition(case_id, body)


@app.post("/cases/{case_id}/evidence")
async def upload_evidence(
    case_id: str,
    evidence_id: str = Query(...),
    uploaded_by: str = Query(...),
    file: UploadFile = File(...),
) -> dict:
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    data = await file.read()
    item = ingest(evidence_id, file.filename or "unnamed", data, uploaded_by)
    evidence_dir = Path("uploads") / case_id
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / item.sha256).write_bytes(data)
    connection.execute(
        """INSERT INTO evidence
           (id, case_id, filename, sha256, size, uploaded_at, uploaded_by)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (item.id, case_id, item.filename, item.sha256, item.size,
         item.uploaded_at, item.uploaded_by),
    )
    connection.commit()
    # Best-effort OCR + PII masking: never fails an evidence upload.
    try:
        evidence_path = evidence_dir / item.sha256
        result = OCRPipeline().run(evidence_path.read_bytes(), item.filename)
        save_ocr_job(
            connection, case_id, item.id, result.engine, "done",
            result.full_text, result.masked_text, result.average_confidence,
            result.below_threshold,
        )
    except Exception:  # noqa: BLE001 - OCR must not break evidence upload
        pass
    return {"id": item.id, "sha256": item.sha256, "size": item.size}


@app.get("/cases/{case_id}/evidence")
def list_evidence(case_id: str) -> list[dict]:
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    rows = connection.execute(
        "SELECT * FROM evidence WHERE case_id = ? ORDER BY uploaded_at",
        (case_id,),
    ).fetchall()
    return [dict(row) for row in rows]


@app.post("/complaints/{case_id}/evidence")
async def upload_complaint_evidence(
    case_id: str,
    evidence_id: str = Query(...),
    uploaded_by: str = Query(...),
    file: UploadFile = File(...),
) -> dict:
    return await upload_evidence(case_id, evidence_id, uploaded_by, file)


@app.post("/cases/{case_id}/evidence/{evidence_id}/ocr")
def run_ocr(case_id: str, evidence_id: str) -> dict:
    """Run OCR + PII masking on an already-uploaded evidence file."""
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    row = connection.execute(
        "SELECT filename, sha256 FROM evidence WHERE id = ? AND case_id = ?",
        (evidence_id, case_id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="evidence not found")
    evidence_path = Path("uploads") / case_id / row["sha256"]
    if not evidence_path.exists():
        raise HTTPException(status_code=404, detail="evidence file not found")
    data = evidence_path.read_bytes()
    try:
        result = OCRPipeline().run(data, row["filename"])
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
        job_id = save_ocr_job(
            connection, case_id, evidence_id, "demo", "failed",
            None, None, None, False,
        )
        return {"job_id": job_id, "engine": "demo", "status": "failed",
                "error": str(exc)}


@app.get("/cases/{case_id}/ocr")
def list_ocr_jobs(case_id: str) -> list[dict]:
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    return ocr_jobs_for_case(connection, case_id)


@app.get("/events")
def list_events(case_id: str | None = None) -> list[dict]:
    if case_id:
        rows = connection.execute(
            "SELECT * FROM integration_outbox WHERE case_id = ? ORDER BY id",
            (case_id,),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM integration_outbox ORDER BY id"
        ).fetchall()
    return [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "adapter": row["adapter"],
            "event_type": row["event_type"],
            "payload": __import__("json").loads(row["payload_json"]),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


@app.post("/cases/{case_id}/sync")
def sync_case(case_id: str, adapter: str, event_type: str) -> dict:
    if load_case(connection, case_id) is None:
        raise HTTPException(status_code=404, detail="case not found")
    adapters = {
        "ecitizen": ECitizenAdapter,
        "oag": OAGRegistryAdapter,
        "lsk": LSKAdvocatesRollAdapter,
        "judiciary": JudiciaryCTSAdapter,
    }
    adapter_class = adapters.get(adapter.lower())
    if adapter_class is None:
        raise HTTPException(status_code=400, detail="unknown adapter")
    case = load_case(connection, case_id)
    event_id = adapter_class(connection).emit(
        case_id, event_type,
        {"case_id": case_id, "state": case.state.value},
    )
    return {"outbox_id": event_id}
