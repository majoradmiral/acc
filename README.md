# ACC Workbench

Local deterministic workbench for complaints, evidence, client-funds ledgers, and tribunal case progression.

## Run

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.api:app --reload
```

Open `http://127.0.0.1:8000/docs`.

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

## Test

```powershell
pytest -q
```

## OCR + PII masking (Week 1)

Evidence uploads are OCR'd automatically (deterministic demo engine when the
system tesseract/pytesseract is unavailable), all extracted text is PII-masked
(emails, phones, ID numbers, allowlisted names), and OCR confidence below the
ledger threshold (0.90) excludes figures pending human review:

- `POST /cases/{case_id}/evidence/{evidence_id}/ocr` — run OCR + masking on an
  uploaded file and store the job
- `GET /cases/{case_id}/ocr` — list OCR jobs for a case

Synthetic demo documents live in `data/cases/` (`statement.pdf`, `blurry_receipt.jpg`).
