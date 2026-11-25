# Synthetic case documents

Synthetic demo documents for the ACC workbench. These are **stubs, not real
scans** — small text files with the expected extensions so the demo OCR
pipeline (`app/ocr_pipeline.py`, demo engine) can reproduce deterministic text
from them.

| File | Case | Demo OCR result |
|------|------|-----------------|
| `statement.pdf` | C-GOLDEN | Clean statement, confidence 0.98 (above the 0.90 ledger threshold) |
| `blurry_receipt.jpg` | C-B | Blurry receipt, confidence 0.55 (below threshold → needs human review) |

To demo: upload a file through `POST /cases/{case_id}/evidence` (OCR + PII
masking runs automatically), or run `POST /cases/{case_id}/evidence/{evidence_id}/ocr`.