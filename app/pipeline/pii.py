"""Deterministic PII masking for OCR'd document text.

No external NLP dependencies: regex-based patterns plus an optional
allowlist of person names. Masking is one-way -- this module never
reconstructs originals, only produces redaction tokens and audit
findings describing what was masked and where.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
import io
from collections.abc import Sequence
from typing import Protocol

from PIL import Image, ImageDraw

MASK_TOKENS = {
    "email": "[EMAIL_REDACTED]",
    "phone": "[PHONE_REDACTED]",
    "id_number": "[ID_REDACTED]",
    "person_name": "[NAME_REDACTED]",
}

# Requires separators between groups so bare amounts (e.g. "4500000")
# are never mistaken for phone numbers.
PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[\s\-])?\(?\d{2,4}\)?[\s\-]\d{3,4}[\s\-]\d{3,4}"
    r"|\+\d{7,15}"
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# 7-8 digit numbers only when an ID keyword appears nearby (avoids
# masking amounts and reference numbers).
ID_RE = re.compile(r"\b\d{7,8}\b")
ID_CONTEXT_RE = re.compile(r"(?i)\b(id|identity|no\.?|number|passport)\b")


@dataclass(frozen=True)
class PIIFinding:
    entity_type: str
    start: int
    end: int
    replacement: str


def _name_findings(text: str, names: tuple[str, ...]) -> list[PIIFinding]:
    findings: list[PIIFinding] = []
    for name in names:
        parts = {part for part in (name, *name.split()) if len(part) >= 2}
        for part in parts:
            for match in re.finditer(r"\b" + re.escape(part) + r"\b", text):
                findings.append(
                    PIIFinding("person_name", match.start(), match.end(),
                               MASK_TOKENS["person_name"])
                )
    return findings


def mask_pii(
    text: str,
    entity_types: tuple[str, ...] = ("email", "phone", "id_number", "person_name"),
    names: tuple[str, ...] = (),
    mask_token: str | None = None,
) -> tuple[str, list[PIIFinding]]:
    """Return (masked_text, findings). Raw PII never appears in findings."""
    findings: list[PIIFinding] = []
    token = mask_token

    if "email" in entity_types:
        for match in EMAIL_RE.finditer(text):
            findings.append(PIIFinding("email", match.start(), match.end(),
                                       token or MASK_TOKENS["email"]))
    if "phone" in entity_types:
        for match in PHONE_RE.finditer(text):
            findings.append(PIIFinding("phone", match.start(), match.end(),
                                       token or MASK_TOKENS["phone"]))
    if "id_number" in entity_types:
        for match in ID_RE.finditer(text):
            start, end = match.span()
            window = text[max(0, start - 25):end]
            if ID_CONTEXT_RE.search(window):
                findings.append(PIIFinding("id_number", start, end,
                                           token or MASK_TOKENS["id_number"]))
    if "person_name" in entity_types and names:
        findings.extend(_name_findings(text, names))

    # Resolve overlapping matches: longest match wins at each start.
    findings.sort(key=lambda f: (f.start, -(f.end - f.start)))
    resolved: list[PIIFinding] = []
    for finding in findings:
        if any(finding.start < existing.end and finding.end > existing.start
               for existing in resolved):
            continue
        resolved.append(finding)

    masked: list[str] = []
    cursor = 0
    for finding in resolved:
        masked.append(text[cursor:finding.start])
        masked.append(finding.replacement)
        cursor = finding.end
    masked.append(text[cursor:])
    return "".join(masked), resolved


class NormalizedBox(Protocol):
    x1: float
    y1: float
    x2: float
    y2: float


def overlay_redactions(
    image_data: bytes,
    boxes: Sequence[NormalizedBox],
) -> bytes:
    """Create a PNG visual overlay without returning or logging OCR text."""
    with Image.open(io.BytesIO(image_data)) as source:
        image = source.convert("RGB")
        draw = ImageDraw.Draw(image)
        width, height = image.size
        for box in boxes:
            left = max(0, min(width, round(box.x1 * width)))
            top = max(0, min(height, round(box.y1 * height)))
            right = max(0, min(width, round(box.x2 * width)))
            bottom = max(0, min(height, round(box.y2 * height)))
            if right > left and bottom > top:
                draw.rectangle((left, top, right, bottom), fill="black")

        output = io.BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()