# ACC Workbench

Local deterministic workbench for the Advocates Complaints Commission (ACC) process:
complaint intake, evidence, client-funds ledgers, IHADR settlement, ACC direct
orders, ADT prosecution, good-standing certificates, and public guidance.

## Run

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.api:app --reload
```

Open `http://127.0.0.1:8000/docs`.

### Workbench sections

- **Case workbench** — register a complaint, issue the advocate notice, investigate,
  refer to IHADR, file ADT charges, record pleas/rulings, reconcile client funds,
  and issue ACC direct orders.
- **File complaint** — capture the ACC Help Form details, choose statutory grounds,
  attach an evidence file, and receive a case reference plus a document checklist.
- **Grounds & documents** — guidance on each ground of professional misconduct and
  the official ACC contact details.
- **Good standing** — issue and verify local demonstration Certificates of Good Standing.

### Main API routes

| Route | Purpose |
|---|---|
| `POST /complaints/intake` | File a formal complaint and open a case |
| `GET /complaints/{case_id}/details` | Complaint, grounds, evidence and document checklist |
| `GET /cases`, `GET /cases/{case_id}` | Track cases and their state-machine position |
| `POST /cases/{case_id}/transitions` | Role-checked case progression with guarded sign-offs |
| `POST /cases/{case_id}/evidence` | Upload evidence (SHA-256, UTC timestamp, best-effort OCR/PII masking) |
| `GET /cases/{case_id}/ledger` | Deterministic client-funds reconciliation |
| `POST /cases/{case_id}/orders`, `GET /cases/{case_id}/orders` | ACC direct orders, including the KSh 100,000 award cap |
| `GET /grounds`, `GET /reference/orders` | Misconduct grounds and order-type reference data |
| `POST /certificates`, `GET /certificates/{number}` | Good-standing certificates |
| `GET /reference/contact` | ACC mandate and official contact details |

Run the API and accessible web workbench together:

```powershell
npm install
npm --prefix web install
npm run dev
```

Open `http://127.0.0.1:5173`.

### Single command (Docker)

```powershell
docker compose up
```

API: `http://127.0.0.1:8000/docs`  Web: `http://127.0.0.1:5173`

## Seed

Benchmark data is seeded explicitly, not on application startup. Restarting the API
or editing files with `--reload` will not reset existing cases. To rebuild the demo
database from scratch:

```powershell
python scripts/seed.py
npm run seed
```

## Test

```powershell
pytest -q
npm --prefix web run test:a11y
npm --prefix web run build
```

Accessibility checks and the advisory Accessibility Review Agent (ARA) are
documented in `ACCESSIBILITY.md` and `agents/accessibility-review-agent.md`.

## OCR + PII masking (Week 1)

Evidence uploads are OCR'd automatically (deterministic demo engine when the
system tesseract/pytesseract is unavailable), all extracted text is PII-masked
(emails, phones, ID numbers, allowlisted names), and OCR confidence below the
ledger threshold (0.90) excludes figures pending human review:

- `POST /cases/{case_id}/evidence/{evidence_id}/ocr` — run OCR + masking on an
  uploaded file and store the job
- `GET /cases/{case_id}/ocr` — list OCR jobs for a case

Synthetic demo documents live in `data/cases/` (`statement.pdf`, `blurry_receipt.jpg`).
