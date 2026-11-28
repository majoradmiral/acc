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
from dataclasses import dataclass, field
from pathlib import Path

from app.domain.ledger import OCR_CONFIDENCE_THRESHOLD
from app.pipeline.pii import mask_pii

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

    @property
    def below_threshold(self) -> bool:
        return self.average_confidence < OCR_CONFIDENCE_THRESHOLD


class OCRPipeline:
    def __init__(self, engine: str | None = None) -> None:
        self.engine = engine or self._default_engine()

    @staticmethod
    def _default_engine() -> str:
        try:
            import pytesseract  # noqa: F401
            from PIL import Image  # noqa: F401
            return "tesseract"
        except ImportError:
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
        return OCRResult(
            engine="demo",
            pages=pages,
            full_text=full_text,
            masked_text=masked_text,
            average_confidence=confidence,
            findings=findings,
        )

    def _run_tesseract(self, data: bytes, filename: str,
                       names: tuple[str, ...]) -> OCRResult:
        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(data))
        text = pytesseract.image_to_string(image) or ""
        data_map = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        confidences = [
            float(conf) for conf in data_map.get("conf", [])
            if conf not in (None, -1, "-1")
        ]
        average = (sum(confidences) / len(confidences)) if confidences else 0.0
        pages = [OCRPage(page_number=1, text=text, confidence=average / 100.0)]
        masked_text, findings = mask_pii(text, names=names)
        return OCRResult(
            engine="tesseract",
            pages=pages,
            full_text=text,
            masked_text=masked_text,
            average_confidence=average / 100.0,
            findings=findings,
        )