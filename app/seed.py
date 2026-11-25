"""Benchmark seed data for the workbench."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
import sqlite3

from app.db import add_ledger_entry, save_case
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

    adr = Case("C-IHADR")
    adr.flags.update({
        "jurisdiction_confirmed_by_human",
        "adr_suitability_confirmed_by_human",
    })
    save_case(connection, adr)

    low_confidence = Case("C-B")
    low_confidence.flags.update({
        "jurisdiction_confirmed_by_human",
        "notice_approved",
    })
    save_case(connection, low_confidence)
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
