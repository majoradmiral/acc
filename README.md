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
- **Division queues** — view role-scoped case assignments, request and decide
  human-to-human handoffs, and identify overdue recorded deadlines.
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
| `GET /management/queues` | Division-scoped assigned cases, pending handoffs, and overdue deadlines |
| `POST /cases/{case_id}/handoffs`, `POST /cases/{case_id}/handoffs/{handoff_id}/accept`, `POST /cases/{case_id}/handoffs/{handoff_id}/reject` | Request a transfer and let the receiving division accept or reject it |
| `GET /cases/{case_id}/handoffs` | View the handoff history for an authorized division |
| `POST /cases/{case_id}/transitions` | Role-checked case progression with guarded sign-offs |
| `POST /cases/{case_id}/evidence` | Upload evidence (SHA-256, UTC timestamp, best-effort OCR/PII masking) |
| `GET /cases/{case_id}/ledger` | Deterministic client-funds reconciliation |
| `GET /events`, `GET /outbox/stats` | Inspect integration events and superadmin-only delivery counts |
| `POST /outbox/process?limit=25`, `POST /outbox/{id}/retry` | Superadmin-only mock processing and dead-letter retry |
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

### Local environment

The web app defaults to the local API at `http://127.0.0.1:8000`. To use a
different API URL, copy the `VITE_API_URL` setting from the root `.env.example`
into `web/.env.local`; Vite loads the web app's local environment file. Keep
`.env.local` out of commits.

The local sign-in issues an in-memory, short-lived demo session after the user
selects a role. It is intentionally not authentication: anyone can select any
role, and sessions disappear when the API restarts. Protected API routes reject
requests without a demo session, but this does not authorize access to real case
data. Docker publishes only on loopback. Before using real data, replace the
demo identity provider with an approved identity provider and enforce verified
case ownership and role permissions.

Division handoffs require the currently assigned officer to request the transfer.
The receiving division's officer must accept it before responsibility moves;
rejection leaves the case in the source queue. `SUPERADMIN` can view all queues
and unassigned cases but cannot request or decide handoffs.

The reliable outbox is an explicitly invoked local demo processor, not a
background service and not a connection to an agency. It claims queued events,
simulates adapter delivery, schedules bounded exponential retries, and marks
exhausted events as dead letters. Only `SUPERADMIN` may process events, inspect
delivery statistics, or manually retry a dead letter; manual retries are
recorded in the case audit chain and outbox. Real adapters must add durable
receiver-side idempotency and operational monitoring before deployment.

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
Production storage and citizen portal deployment gates are documented in
[`docs/production-readiness-plan.md`](docs/production-readiness-plan.md).

## Branching and publishing

Keep work on a short-lived branch rather than committing directly to `main`.
Before committing, review `git status --short`, inspect the intended changes,
run `git diff --check`, and run the relevant tests above. Stage only the files
intended for that commit; avoid `git add .` when unrelated or untracked work is
present.

After committing, publish a branch and open a pull request for review:

```powershell
git push -u origin <branch-name>
```

Use a descriptive commit subject and body so the published change explains its
scope, tests, and any known limitations. Do not force-push shared branches or
include local environment files, databases, uploads, credentials, or build
outputs.

## OCR + PII masking (Week 1)

Evidence uploads are OCR'd automatically (deterministic demo engine when the
system tesseract/pytesseract is unavailable), all extracted text is PII-masked
(emails, phones, ID numbers, allowlisted names), and OCR confidence below the
ledger threshold (0.90) excludes figures pending human review:

- `POST /cases/{case_id}/evidence/{evidence_id}/ocr` — run OCR + masking on an
  uploaded file and store the job
- `GET /cases/{case_id}/ocr` — list OCR jobs for a case

Synthetic demo documents live in `data/cases/` (`statement.pdf`, `blurry_receipt.jpg`).
