"""Benchmark seed data for the workbench."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from decimal import Decimal
import sqlite3

from app.domain.complaints import Complaint, Ground, utc_now
from app.db import add_ledger_entry, load_case, save_case, save_complaint, transaction
from app.domain.ledger import Direction, Entry
from app.domain.state_machine import Case, Role


def _ensure_case(
    connection: sqlite3.Connection,
    case: Case,
    complaint: Complaint | None = None,
    entries: Iterable[Entry] = (),
) -> None:
    """Insert a benchmark case only when it is not already present."""
    if load_case(connection, case.id) is not None:
        return
    with transaction(connection):
        save_case(connection, case)
        if complaint is not None:
            save_complaint(connection, complaint)
        for entry in entries:
            add_ledger_entry(connection, case.id, entry)


def _demo_complaint(case_id: str, grounds: tuple[Ground, ...], summary: str,
                    remedy: str, phone: str, amount: Decimal | None = None) -> Complaint:
    return Complaint(
        case_id=case_id,
        complainant_name="Demo Complainant",
        complainant_email="complainant@example.com",
        complainant_phone=phone,
        respondent_advocate="Demo Advocate",
        respondent_firm="Demo & Associates",
        grounds=grounds,
        summary=summary,
        remedy_requested=remedy,
        requested_amount=amount,
        submitted_at=utc_now(),
    )


def seed_benchmark_cases(
    connection: sqlite3.Connection,
    reset: bool = False,
) -> list[str]:
    """Add benchmark cases without disturbing existing work.

    ``reset=True`` is an explicit rebuild and removes all C-% cases first.
    """
    if reset:
        with transaction(connection):
            connection.execute("DELETE FROM ledger_entries WHERE case_id LIKE 'C-%'")
            connection.execute("DELETE FROM evidence WHERE case_id LIKE 'C-%'")
            connection.execute("DELETE FROM integration_outbox WHERE case_id LIKE 'C-%'")
            connection.execute("DELETE FROM ocr_jobs WHERE case_id LIKE 'C-%'")
            connection.execute("DELETE FROM acc_orders WHERE case_id LIKE 'C-%'")
            connection.execute("DELETE FROM complaints WHERE case_id LIKE 'C-%'")
            connection.execute("DELETE FROM cases WHERE id LIKE 'C-%'")

    golden = Case("C-GOLDEN")
    golden.flags.update({
        "jurisdiction_confirmed_by_human",
        "notice_approved",
    })
    _ensure_case(
        connection,
        golden,
        _demo_complaint(
            golden.id,
            (Ground.CLIENT_FUNDS, Ground.FEES),
            "Land-sale proceeds were received by the advocate but only partly remitted to the client.",
            "Surrender of undisputed funds and an itemized fee note",
            "+254700000001",
        ),
        [
            Entry(date(2026, 1, 10), Decimal("4500000"),
                  Direction.RECEIVED_FROM_CLIENT, "Land sale proceeds", "EV-1", 1),
            Entry(date(2026, 2, 20), Decimal("1200000"),
                  Direction.REFUNDED_TO_CLIENT, "Remittance to client", "EV-2", 2),
        ],
    )

    redirected = Case("C-C")
    redirected.flags.add("jurisdiction_confirmed_by_human")
    redirected.apply("redirect", "registry-seed", Role.REGISTRY)
    _ensure_case(
        connection,
        redirected,
        _demo_complaint(
            redirected.id,
            (Ground.FEES,),
            "The advocate charged fees without a signed fee agreement or an itemized note.",
            "Itemized fee note",
            "+254700000002",
        ),
    )

    adr = Case("C-IHADR")
    adr.flags.update({
        "jurisdiction_confirmed_by_human",
        "adr_suitability_confirmed_by_human",
    })
    _ensure_case(
        connection,
        adr,
        _demo_complaint(
            adr.id,
            (Ground.FILE_RELEASE,),
            "The advocate has not released the client file after repeated written requests.",
            "Release of file through IHADR settlement",
            "+254700000003",
        ),
    )

    low_confidence = Case("C-B")
    low_confidence.flags.update({
        "jurisdiction_confirmed_by_human",
        "notice_approved",
    })
    _ensure_case(
        connection,
        low_confidence,
        _demo_complaint(
            low_confidence.id,
            (Ground.CLIENT_FUNDS, Ground.NEGLIGENCE),
            "A receipt for a remittance is illegible and the balance has not been explained.",
            "Reconciliation of client funds",
            "+254700000004",
            Decimal("85000"),
        ),
        [
            Entry(date(2026, 1, 15), Decimal("800000"),
                  Direction.RECEIVED_FROM_CLIENT, "Verified client proceeds", "EV-B-1", 1),
            Entry(date(2026, 1, 20), Decimal("300000"),
                  Direction.REFUNDED_TO_CLIENT, "Blurry receipt", "EV-B-2", 2,
                  ocr_confidence=0.55),
        ],
    )

    return [golden.id, low_confidence.id, redirected.id, adr.id]
