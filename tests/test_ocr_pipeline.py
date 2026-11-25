from importlib import reload

from fastapi.testclient import TestClient

import app.api
from app.ocr_pipeline import OCRPipeline
from app.pii import mask_pii


def test_masks_email_phone_id_and_name():
    text = ("Contact Aisha Njeri on +254 700 123 456 or aisha@example.com. "
            "ID No: 12345678.")
    masked, findings = mask_pii(text, names=("Aisha Njeri",))
    assert "[EMAIL_REDACTED]" in masked
    assert "[PHONE_REDACTED]" in masked
    assert "[ID_REDACTED]" in masked
    assert "[NAME_REDACTED]" in masked
    assert "aisha@example.com" not in masked
    assert "+254 700 123 456" not in masked
    assert "12345678" not in masked
    assert "Aisha" not in masked and "Njeri" not in masked
    assert len(findings) == 4


def test_amounts_are_not_masked_as_pii():
    text = "Batch 12345678 total 4500000; gap 3300000."
    masked, findings = mask_pii(text)
    assert masked == text
    assert findings == []


def test_findings_never_contain_raw_pii():
    text = "secret@ke.law and 0700 123 456"
    masked, findings = mask_pii(text)
    for finding in findings:
        assert "@" not in finding.replacement
        assert "+" not in finding.replacement


def test_ocr_demo_statement_high_confidence():
    result = OCRPipeline().run(b"fake bytes", "statement.pdf")
    assert result.engine == "demo"
    assert result.average_confidence == 0.98
    assert not result.below_threshold
    assert "KES 4,500,000" in result.full_text


def test_ocr_demo_statement_masks_pii_by_default():
    result = OCRPipeline().run(b"fake bytes", "statement.pdf")
    assert "[PHONE_REDACTED]" in result.masked_text
    assert "[ID_REDACTED]" in result.masked_text
    assert "+254 700 123 456" not in result.masked_text
    assert "12345678" not in result.masked_text


def test_ocr_demo_blurry_is_below_threshold():
    result = OCRPipeline().run(b"fake bytes", "blurry_receipt.jpg")
    assert result.average_confidence == 0.55
    assert result.below_threshold


def test_ocr_demo_unknown_document_placeholder():
    result = OCRPipeline().run(b"fake bytes", "mystery.tif")
    assert result.average_confidence == 0.50
    assert result.below_threshold
    assert "mystery" in result.full_text


def test_ocr_below_threshold_matches_ledger_threshold():
    from app.ledger import OCR_CONFIDENCE_THRESHOLD
    result = OCRPipeline().run(b"fake bytes", "blurry_receipt.jpg")
    assert result.below_threshold == (
        result.average_confidence < OCR_CONFIDENCE_THRESHOLD
    )


def _seeded_client(tmp_path, monkeypatch):
    monkeypatch.setenv("ACC_DATABASE", str(tmp_path / "test.db"))
    module = reload(app.api)
    client = TestClient(module.app)
    return client, module


def test_upload_runs_ocr_and_stores_masked_text(tmp_path, monkeypatch):
    client, _ = _seeded_client(tmp_path, monkeypatch)
    with client:
        assert client.post("/cases", params={"case_id": "C-OCR"}).status_code == 200
        response = client.post(
            "/cases/C-OCR/evidence",
            params={"evidence_id": "EV-OCR", "uploaded_by": "demo-officer"},
            files={"file": ("statement.pdf", b"fake bytes", "application/pdf")},
        )
        assert response.status_code == 200, response.text
        jobs = client.get("/cases/C-OCR/ocr").json()
        assert len(jobs) == 1
        job = jobs[0]
        assert job["status"] == "done"
        assert job["engine"] == "demo"
        assert job["average_confidence"] == 0.98
        assert not job["below_threshold"]
        assert job["masked_text"] is not None
        assert "[PHONE_REDACTED]" in job["masked_text"]
        assert "[ID_REDACTED]" in job["masked_text"]
        assert "+254 700 123 456" not in job["masked_text"]


def test_run_ocr_endpoint_marks_blurry_evidence(tmp_path, monkeypatch):
    client, _ = _seeded_client(tmp_path, monkeypatch)
    with client:
        assert client.post("/cases", params={"case_id": "C-OCR2"}).status_code == 200
        client.post(
            "/cases/C-OCR2/evidence",
            params={"evidence_id": "EV-BLURRY", "uploaded_by": "demo-officer"},
            files={"file": ("blurry_receipt.jpg", b"fake bytes", "image/jpeg")},
        )
        response = client.post("/cases/C-OCR2/evidence/EV-BLURRY/ocr")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["below_threshold"]
        assert body["average_confidence"] == 0.55
        assert body["masked_text"] is not None