"""Evidence integrity: SHA-256 on raw bytes and UTC timestamps."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    filename: str
    sha256: str
    size: int
    uploaded_at: str
    uploaded_by: str


def ingest(evidence_id: str, filename: str, data: bytes, uploaded_by: str) -> EvidenceItem:
    return EvidenceItem(
        evidence_id,
        filename,
        hashlib.sha256(data).hexdigest(),
        len(data),
        datetime.now(timezone.utc).isoformat(),
        uploaded_by,
    )


def verify(item: EvidenceItem, data: bytes) -> bool:
    return hashlib.sha256(data).hexdigest() == item.sha256
