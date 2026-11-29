"""Benchmark seed assertions for Week 1 demo readiness.

These tests lock the three planned demo cases:
- C-GOLDEN: land-sale proceeds with a 3,300,000 KES unaccounted gap.
- C-B: low-confidence OCR amount is held out of totals until human verification.
- C-C: out-of-mandate fee/taxation matter is redirected.
"""
from __future__ import annotations

from decimal import Decimal


def test_seeded_golden_case_has_expected_gap(client):
    response = client.get("/cases/C-GOLDEN/ledger")
    assert response.status_code == 200, response.text
    body = response.json()
    assert Decimal(body["received"]) == Decimal("4500000")
    assert Decimal(body["accounted"]) == Decimal("1200000")
    assert Decimal(body["unaccounted_gap"]) == Decimal("3300000")
    assert body["needs_human_review"] is False


def test_seeded_low_confidence_case_is_held_until_verified(client):
    before = client.get("/cases/C-B/ledger")
    assert before.status_code == 200, before.text
    body = before.json()
    assert Decimal(body["received"]) == Decimal("800000")
    assert Decimal(body["accounted"]) == Decimal("0")
    assert Decimal(body["unaccounted_gap"]) == Decimal("800000")
    assert body["needs_human_review"] is True
    assert len(body["pending_review"]) == 1
    assert body["pending_review"][0]["source_evidence_id"] == "EV-B-2"

    verify = client.post(
        "/ledger/EV-B-2/verify",
        params={"case_id": "C-B", "verified_by": "officer-test"},
    )
    assert verify.status_code == 200, verify.text

    after = client.get("/cases/C-B/ledger")
    assert after.status_code == 200, after.text
    verified = after.json()
    assert Decimal(verified["received"]) == Decimal("800000")
    assert Decimal(verified["accounted"]) == Decimal("300000")
    assert Decimal(verified["unaccounted_gap"]) == Decimal("500000")
    assert verified["needs_human_review"] is False


def test_seeded_redirected_case_is_out_of_mandate(client):
    response = client.get("/cases/C-C")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["state"] == "REDIRECTED"
