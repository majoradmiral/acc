"""OCR pipeline for case document evidence.

Tries pytesseract (system tesseract binary) when available, otherwise
falls back to a deterministic demo engine so the workbench runs with
no system ML dependencies. OCR confidence is compared against
``app.domain.ledger.OCR_CONFIDENCE_THRESHOLD`` (0.90): below-threshold pages
are excluded from ledger figures and flagged for human review. All
extracted text is PII-masked before it is stored or returned.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from typing import Literal
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.ledger import OCR_CONFIDENCE_THRESHOLD
from app.pipeline.pii import mask_pii
from app.pipeline.preprocessing import preprocess_document_image

# Synthetic demo documents keyed by filename stem. The demo engine
# reproduces these deterministically; real scans use the tesseract path.
DEMO_DOCS: dict[str, tuple[str, float]] = {
    "statement": (
        "Client statement\nAccount: KE999102\n"
        "Balance: KES 4,500,000.00\n"
        "ID No: 12345678\nContact: +254 700 123 456\n"
        "Holder: Aisha Njeri\n",
        0.98,
    ),
    "blurry_receipt": (
        "Receipt ... total: 300,000 ...",
        0.55,
    ),
}


def split_pdf_pages(data: bytes) -> list[bytes]:
    """Render each PDF page to a private PNG byte stream."""
    import pypdfium2 as pdfium

    if not data.startswith(b"%PDF"):
        raise ValueError("input is not a PDF")
    document = pdfium.PdfDocument(data)
    try:
        if len(document) == 0:
            raise ValueError("PDF contains no pages")
        pages: list[bytes] = []
        for index in range(len(document)):
            page = document[index]
            bitmap = page.render(scale=2.0)
            with bitmap.to_pil().convert("RGB") as rendered:
                output = io.BytesIO()
                rendered.save(output, format="PNG")
                pages.append(output.getvalue())
            page.close()
        return pages
    finally:
        document.close()


def is_blank_image(image_data: bytes) -> bool:
    """Detect a uniform/low-information page before invoking OCR."""
    import numpy as np
    from PIL import Image, ImageStat

    with Image.open(io.BytesIO(image_data)).convert("L") as grayscale:
        grayscale.thumbnail((256, 256))
        stats = ImageStat.Stat(grayscale)
        extrema = grayscale.getextrema()
        stddev = float(stats.stddev[0])
        if stddev < 8.0:
            return True
        pixels = np.asarray(grayscale)
        if extrema is not None and extrema[1] - extrema[0] < 12:
            return True
        return float(np.count_nonzero(pixels < 245)) < 0.002 * pixels.size


def detect_block_type(line: str) -> Literal["text", "table", "checkbox", "handwriting"]:
    stripped = line.strip()
    if re.search(r"^\s*(?:\[[\sxX]?\]|☐|☒)", stripped):
        return "checkbox"
    if "|" in stripped or "\t" in stripped:
        return "table"
    if len(re.findall(r"\S+\s{2,}\S+", stripped)) >= 1:
        return "table"
    return "text"


def extract_key_value_fields(
    text: str,
    names: tuple[str, ...] = (),
) -> dict[str, str | int | float | bool | None]:
    fields: dict[str, str | int | float | bool | None] = {}
    for line in text.splitlines():
        match = re.match(r"^([^:]{1,60}):\s*(.+)$", line.strip())
        if not match:
            continue
        key = match.group(1).strip()
        value = match.group(2).strip()
        if re.search(r"(?i)\b(id|identity|passport|number)\b", key):
            id_match = re.fullmatch(r"\d{7,8}", value)
            if id_match:
                masked_value = "[ID_REDACTED]"
            else:
                masked_value, _ = mask_pii(value, names=names)
        else:
            masked_value, _ = mask_pii(value, names=names)
        fields[key] = masked_value
    return fields


def build_layout_blocks(
    text: str,
    confidence: float,
    names: tuple[str, ...] = (),
) -> list["OCRBlock"]:
    lines = text.splitlines()
    if not lines:
        return []
    blocks: list[OCRBlock] = []
    line_count = len(lines)
    for index, line in enumerate(lines):
        masked_text, _ = mask_pii(line, names=names)
        blocks.append(
            OCRBlock(
                text=line,
                masked_text=masked_text,
                block_type=detect_block_type(line),
                bbox=BoundingBox(
                    x1=0.0,
                    y1=index / line_count,
                    x2=1.0,
                    y2=(index + 1) / line_count,
                ),
                confidence=confidence,
                requires_review=confidence < OCR_CONFIDENCE_THRESHOLD,
            )
        )
    return blocks


class BoundingBox(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    x1: float = Field(ge=0.0, le=1.0)
    y1: float = Field(ge=0.0, le=1.0)
    x2: float = Field(ge=0.0, le=1.0)
    y2: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def coordinates_are_ordered(self) -> "BoundingBox":
        if self.x1 > self.x2 or self.y1 > self.y2:
            raise ValueError("bounding box coordinates must be ordered")
        return self


class OCRBlock(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    text: str
    masked_text: str
    block_type: Literal["text", "table", "checkbox", "handwriting"]
    bbox: BoundingBox
    confidence: float = Field(ge=0.0, le=1.0)
    requires_review: bool


class OCRResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    engine: str
    raw_markdown: str
    blocks: list[OCRBlock]
    extracted_fields: dict[str, str | int | float | bool | None]
    average_confidence: float = Field(ge=0.0, le=1.0)
    below_threshold: bool
    quality_status: Literal["ok", "review", "reject"] = "ok"
    quality_message: str = ""
    deskew_angle: float = 0.0


@dataclass(frozen=True)
class OCRPage:
    page_number: int
    text: str
    confidence: float


@dataclass
class OCRResult:
    engine: str
    pages: list[OCRPage]
    full_text: str
    masked_text: str
    average_confidence: float
    findings: list = field(default_factory=list)
    raw_markdown: str = ""
    blocks: list = field(default_factory=list)
    extracted_fields: dict = field(default_factory=dict)
    redacted_visual_png: bytes | None = None
    quality_status: str = "ok"
    quality_message: str = ""
    deskew_angle: float = 0.0

    @property
    def below_threshold(self) -> bool:
        return self.average_confidence < OCR_CONFIDENCE_THRESHOLD


class OCRPipeline:
    def __init__(self, engine: str | None = None) -> None:
        self.engine = engine or self._default_engine()

    @staticmethod
    def _default_engine() -> str:
        try:
            import pytesseract
            from PIL import Image  # noqa: F401
            pytesseract.get_tesseract_version()
            return "tesseract"
        except ImportError:
            return "demo"
        except (OSError, pytesseract.pytesseract.TesseractNotFoundError):
            return "demo"

    def run(
        self,
        data: bytes,
        filename: str,
        names: tuple[str, ...] = (),
    ) -> OCRResult:
        if self.engine == "tesseract":
            return self._run_tesseract(data, filename, names)
        return self._run_demo(data, filename, names)

    @staticmethod
    def _build_blocks(
        text: str,
        confidence: float,
        names: tuple[str, ...],
    ) -> tuple[list[OCRBlock], list]:
        blocks = build_layout_blocks(text, confidence, names)
        findings: list = []
        _, findings = mask_pii(text, names=names)
        return blocks, findings

    def _run_demo(self, data: bytes, filename: str,
                  names: tuple[str, ...]) -> OCRResult:
        stem = Path(filename).stem.lower()
        text, confidence = DEMO_DOCS.get(
            stem,
            (f"[OCR placeholder] no demo text for {filename}", 0.50),
        )
        pages = [OCRPage(page_number=1, text=text, confidence=confidence)]
        full_text = "\n".join(page.text for page in pages)
        masked_text, findings = mask_pii(full_text, names=names)
        blocks, _ = self._build_blocks(full_text, confidence, names)
        return OCRResult(
            engine="demo",
            pages=pages,
            full_text=full_text,
            masked_text=masked_text,
            average_confidence=confidence,
            findings=findings,
            raw_markdown=full_text,
            blocks=blocks,
            extracted_fields=extract_key_value_fields(full_text, names),
            quality_status="ok",
            quality_message="",
            deskew_angle=0.0,
        )

    @staticmethod
    def _ocr_tesseract_image(
        image_data: bytes,
        page_number: int,
        names: tuple[str, ...],
    ) -> tuple[OCRPage, str, list, list[OCRBlock]]:
        import pytesseract
        from PIL import Image

        if is_blank_image(image_data):
            return OCRPage(page_number, "", 0.0), "", [], []

        image = Image.open(io.BytesIO(image_data))
        width, height = image.size
        text = pytesseract.image_to_string(image) or ""
        data_map = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        confidences = [
            float(conf) for conf in data_map.get("conf", [])
            if conf not in (None, -1, "-1")
        ]
        average = (sum(confidences) / len(confidences)) if confidences else 0.0
        masked_text, findings = mask_pii(text, names=names)
        lines: dict[tuple[int, int, int], dict] = {}
        for index, word in enumerate(data_map.get("text", [])):
            if not str(word).strip():
                continue
            key = (
                int(data_map["page_num"][index]),
                int(data_map["block_num"][index]),
                int(data_map["line_num"][index]),
            )
            line = lines.setdefault(key, {"words": [], "left": width, "top": height,
                                           "right": 0, "bottom": 0})
            line["words"].append(str(word))
            line["left"] = min(line["left"], int(data_map["left"][index]))
            line["top"] = min(line["top"], int(data_map["top"][index]))
            line["right"] = max(line["right"], int(data_map["left"][index]) +
                                int(data_map["width"][index]))
            line["bottom"] = max(line["bottom"], int(data_map["top"][index]) +
                                 int(data_map["height"][index]))

        blocks: list[OCRBlock] = []
        for line in lines.values():
            line_text = " ".join(line["words"])
            masked_line, _ = mask_pii(line_text, names=names)
            line_confidence = average / 100.0
            blocks.append(
                OCRBlock(
                    text=line_text,
                    masked_text=masked_line,
                    block_type=detect_block_type(line_text),
                    bbox=BoundingBox(
                        x1=line["left"] / width,
                        y1=line["top"] / height,
                        x2=line["right"] / width,
                        y2=line["bottom"] / height,
                    ),
                    confidence=line_confidence,
                    requires_review=line_confidence < OCR_CONFIDENCE_THRESHOLD,
                )
            )
        return (
            OCRPage(page_number, text, average / 100.0),
            masked_text,
            findings,
            blocks,
        )

    def _run_tesseract(self, data: bytes, filename: str,
                       names: tuple[str, ...]) -> OCRResult:
        if filename.lower().endswith(".pdf") or data.startswith(b"%PDF"):
            page_images = split_pdf_pages(data)
        else:
            page_images = [data]

        pages: list[OCRPage] = []
        masked_pages: list[str] = []
        all_findings: list = []
        all_blocks: list[OCRBlock] = []
        quality_statuses: list[str] = []
        quality_messages: list[str] = []
        deskew_angles: list[float] = []
        for page_number, image_data in enumerate(page_images, start=1):
            preprocessing = preprocess_document_image(image_data)
            quality_statuses.append(preprocessing.quality.status)
            if preprocessing.quality.message:
                quality_messages.append(preprocessing.quality.message)
            deskew_angles.append(preprocessing.deskew_angle)
            if preprocessing.quality.status == "reject":
                page = OCRPage(page_number, "", 0.0)
                masked_text = ""
                findings = []
                blocks = []
            else:
                page, masked_text, findings, blocks = self._ocr_tesseract_image(
                    preprocessing.image_png, page_number, names
                )
            pages.append(page)
            masked_pages.append(masked_text)
            all_findings.extend(findings)
            all_blocks.extend(blocks)

        full_text = "\n\n".join(page.text for page in pages)
        masked_text = "\n\n".join(text for text in masked_pages if text)
        confidences = [page.confidence for page in pages]
        average = (
            sum(confidences) / len(confidences)
            if confidences
            else 0.0
        )
        if "reject" in quality_statuses:
            aggregate_quality = "reject"
        elif "review" in quality_statuses:
            aggregate_quality = "review"
        else:
            aggregate_quality = "ok"
        return OCRResult(
            engine="tesseract",
            pages=pages,
            full_text=full_text,
            masked_text=masked_text,
            average_confidence=average,
            findings=all_findings,
            raw_markdown=full_text,
            blocks=all_blocks,
            extracted_fields=extract_key_value_fields(full_text, names),
            quality_status=aggregate_quality,
            quality_message=" ".join(dict.fromkeys(quality_messages)),
            deskew_angle=(
                sum(deskew_angles) / len(deskew_angles)
                if deskew_angles
                else 0.0
            ),
        )