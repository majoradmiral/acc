"""Benchmark seed data for the workbench."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
import sqlite3

from app.complaints import Complaint, Ground, utc_now
from app.db import add_ledger_entry, save_case, save_complaint
from app.ledger import Direction, Entry
from app.state_machine import Case, Role


def seed_benchmark_cases(connection: sqlite3.Connection) -> list[str]:
    connection.execute("DELETE FROM ledger_entries WHERE case_id LIKE 'C-%'")
    connection.execute("DELETE FROM evidence WHERE case_id LIKE 'C-%'")
    connection.execute("DELETE FROM integration_outbox WHERE case_id LIKE 'C-%'")
    connection.commit()
    golden = Case("C-GOLDEN")
    golden.flags.update({
        "jurisdiction_confirmed_by_human",
        "notice_approved",
    })
    save_case(connection, golden)
    save_complaint(connection, Complaint(
        case_id=golden.id,
        complainant_name="Demo Complainant",
        complainant_email="complainant@example.com",
        complainant_phone="+254700000001",
        respondent_advocate="Demo Advocate",
        respondent_firm="Demo & Associates",
        grounds=(Ground.CLIENT_FUNDS, Ground.FEES),
        summary="Land-sale proceeds were received by the advocate but only partly remitted to the client.",
        remedy_requested="Surrender of undisputed funds and an itemized fee note",
        requested_amount=None,
        submitted_at=utc_now(),
    ))
    add_ledger_entry(connection, golden.id, Entry(
        date(2026, 1, 10), Decimal("4500000"),
        Direction.RECEIVED_FROM_CLIENT, "Land sale proceeds",
        "EV-1", 1,
    ))
    add_ledger_entry(connection, golden.id, Entry(
        date(2026, 2, 20), Decimal("1200000"),
        Direction.REFUNDED_TO_CLIENT, "Remittance to client",
        "EV-2", 2,
    ))

    redirected = Case("C-C")
    redirected.flags.add("jurisdiction_confirmed_by_human")
    redirected.apply("redirect", "registry-seed", Role.REGISTRY)
    save_case(connection, redirected)
    save_complaint(connection, Complaint(
        case_id=redirected.id,
        complainant_name="Demo Complainant",
        complainant_email="complainant@example.com",
        complainant_phone="+254700000002",
        respondent_advocate="Demo Advocate",
        respondent_firm="Demo & Associates",
        grounds=(Ground.FEES,),
        summary="The advocate charged fees without a signed fee agreement or an itemized note.",
        remedy_requested="Itemized fee note",
        requested_amount=None,
        submitted_at=utc_now(),
    ))

    adr = Case("C-IHADR")
    adr.flags.update({
        "jurisdiction_confirmed_by_human",
        "adr_suitability_confirmed_by_human",
    })
    save_case(connection, adr)
    save_complaint(connection, Complaint(
        case_id=adr.id,
        complainant_name="Demo Complainant",
        complainant_email="complainant@example.com",
        complainant_phone="+254700000003",
        respondent_advocate="Demo Advocate",
        respondent_firm="Demo & Associates",
        grounds=(Ground.FILE_RELEASE,),
        summary="The advocate has not released the client file after repeated written requests.",
        remedy_requested="Release of file through IHADR settlement",
        requested_amount=None,
        submitted_at=utc_now(),
    ))

    low_confidence = Case("C-B")
    low_confidence.flags.update({
        "jurisdiction_confirmed_by_human",
        "notice_approved",
    })
    save_case(connection, low_confidence)
    save_complaint(connection, Complaint(
        case_id=low_confidence.id,
        complainant_name="Demo Complainant",
        complainant_email="complainant@example.com",
        complainant_phone="+254700000004",
        respondent_advocate="Demo Advocate",
        respondent_firm="Demo & Associates",
        grounds=(Ground.CLIENT_FUNDS, Ground.NEGLIGENCE),
        summary="A receipt for a remittance is illegible and the balance has not been explained.",
        remedy_requested="Reconciliation of client funds",
        requested_amount=Decimal("85000"),
        submitted_at=utc_now(),
    ))
    add_ledger_entry(connection, low_confidence.id, Entry(
        date(2026, 1, 15), Decimal("800000"),
        Direction.RECEIVED_FROM_CLIENT, "Verified client proceeds",
        "EV-B-1", 1,
    ))
    add_ledger_entry(connection, low_confidence.id, Entry(
        date(2026, 1, 20), Decimal("300000"),
        Direction.REFUNDED_TO_CLIENT, "Blurry receipt",
        "EV-B-2", 2, ocr_confidence=0.55,
    ))

    return [golden.id, low_confidence.id, redirected.id, adr.id]
