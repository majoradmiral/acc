from app.pipeline.ocr import (
    OCRPipeline,
    BoundingBox,
    OCRBlock,
    OCRResponse,
    split_pdf_pages,
    is_blank_image,
    detect_block_type,
    extract_key_value_fields,
    build_layout_blocks,
)
from app.pipeline.pii import mask_pii, overlay_redactions
from PIL import Image
import io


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
    from app.domain.ledger import OCR_CONFIDENCE_THRESHOLD
    result = OCRPipeline().run(b"fake bytes", "blurry_receipt.jpg")
    assert result.below_threshold == (
        result.average_confidence < OCR_CONFIDENCE_THRESHOLD
    )


def test_upload_runs_ocr_and_stores_masked_text(client):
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
    assert job["redaction_count"] >= 2
    assert job["masked_blocks"]
    assert all("text" not in block for block in job["masked_blocks"])
    assert job["quality_status"] == "ok"
    # Raw OCR text may contain PII; do not persist it in the DB.
    assert job["full_text"] is None


def test_run_ocr_endpoint_marks_blurry_evidence(client):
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


def test_normalized_bounding_box_rejects_out_of_range_coordinates():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        BoundingBox(x1=-0.1, y1=0.0, x2=0.5, y2=0.5)


def test_strict_ocr_response_contains_blocks_and_confidence_flags():
    response = OCRResponse(
        engine="demo",
        raw_markdown="Statement",
        blocks=[
            OCRBlock(
                text="Statement",
                masked_text="Statement",
                block_type="text",
                bbox=BoundingBox(x1=0.0, y1=0.0, x2=1.0, y2=0.1),
                confidence=0.98,
                requires_review=False,
            )
        ],
        extracted_fields={},
        average_confidence=0.98,
        below_threshold=False,
    )
    assert response.model_config["extra"] == "forbid"
    assert response.blocks[0].bbox.x2 == 1.0


def test_overlay_redactions_draws_only_inside_normalized_regions():
    source = Image.new("RGB", (100, 50), "white")
    buffer = io.BytesIO()
    source.save(buffer, format="PNG")

    output = overlay_redactions(
        buffer.getvalue(),
        [BoundingBox(x1=0.1, y1=0.2, x2=0.3, y2=0.4)],
    )
    redacted = Image.open(io.BytesIO(output)).convert("RGB")

    assert redacted.size == (100, 50)
    assert redacted.getpixel((20, 15)) == (0, 0, 0)
    assert redacted.getpixel((80, 40)) == (255, 255, 255)


def test_pdf_page_splitter_returns_each_page_as_png():
    first = Image.new("RGB", (120, 80), "white")
    from PIL import ImageDraw
    ImageDraw.Draw(first).rectangle((10, 10, 110, 20), fill="black")
    second = Image.new("RGB", (120, 80), "black")
    pdf_buffer = io.BytesIO()
    first.save(pdf_buffer, format="PDF", save_all=True, append_images=[second])

    pages = split_pdf_pages(pdf_buffer.getvalue())

    assert len(pages) == 2
    assert Image.open(io.BytesIO(pages[0])).size == (240, 160)
    assert is_blank_image(pages[0]) is False
    assert is_blank_image(pages[1]) is True


def test_blank_pdf_image_is_not_sent_to_ocr_as_text():
    blank = Image.new("L", (120, 80), 255)
    buffer = io.BytesIO()
    blank.save(buffer, format="PNG")

    assert is_blank_image(buffer.getvalue()) is True


def test_layout_detection_classifies_tables_and_checkboxes():
    assert detect_block_type("Item | Amount") == "table"
    assert detect_block_type("Name\tAccount") == "table"
    assert detect_block_type("[ ] Confirmed") == "checkbox"
    assert detect_block_type("[x] Reconciled") == "checkbox"
    assert detect_block_type("Free text paragraph") == "text"


def test_key_value_extraction_returns_masked_fields_only():
    text = (
        "Account: KE999102\n"
        "Phone: +254 700 123 456\n"
        "ID No: 12345678\n"
        "Balance: KES 4,500,000.00"
    )
    fields = extract_key_value_fields(text, names=("Aisha Synthetic",))

    assert fields["Account"] == "KE999102"
    assert fields["Phone"] == "[PHONE_REDACTED]"
    assert fields["ID No"] == "[ID_REDACTED]"
    assert fields["Balance"] == "KES 4,500,000.00"
    assert "+254 700 123 456" not in repr(fields)


def test_layout_blocks_preserve_order_and_normalized_positions():
    blocks = build_layout_blocks(
        "Item | Amount\nFee | KES 100\n[ ] Confirmed",
        confidence=0.95,
        names=(),
    )

    assert [block.block_type for block in blocks] == [
        "table",
        "table",
        "checkbox",
    ]
    assert [block.bbox.y1 for block in blocks] == [0.0, 1 / 3, 2 / 3]