# AGENTS.md — ACC case workbench

Read this file first. It is the source of truth for repository structure, coding
rules and workflow status. Coding agents must follow it strictly.

## What this system is

An AI-assisted case workbench for the Advocates Complaints Commission (ACC).
It takes a complaint from filing to a tribunal-ready file. Officers make every
legal decision. Evidence is hashed and timestamped, client funds are
reconciled, each workflow step is approved by a named human, and the hash-chained
audit records who did what. Mock eCitizen, LSK, OAG and Judiciary connectors run
locally and can be swapped for real ones later.

## Three planes — keep them separate

| Plane | Location | Rule |
|---|---|---|
| A — System of record | `app/domain`, `app/services`, `app/db`, `app/api`, `app/adapters`, `app/pipeline` | Authoritative case facts. One truth: `acc.db`. |
| B — Assistance agents | `agents/` | Advisory only. Never a statutory decision-maker. |
| C — Governance / research | `app/control_plane/`, `governance/`, `research/`, `evals/` | Prompts, models, drafts, logs, approvals, pointer IDs only. Never a second case database. |

## Backend organisation and dependency rule

```
api   -> services -> domain
             |          ^
             +-> db, adapters, pipeline
```

Dependencies point inward only. Domain imports nothing from services, api, db,
adapters or pipeline.

- **`app/domain/`** — pure logic, no database or network: `state_machine.py`,
  `ledger.py`, `evidence.py`, `complaints.py`. Contracts are frozen: do not
  change `state_machine.py` or `ledger.py` without asking the user.
- **`app/services/`** — load a case, call the domain, save it, write the audit
  entry, fire a sync event. Business orchestration lives here, not in routes.
- **`app/adapters/`** — one interface per agency (`__init__.py` holds the mock
  outbox emitters today). Real adapters come later behind the same interface.
- **`app/db/`** — SQLite connection, transaction, repositories and migrations
  (`__init__.py`, `migrations.py`).
- **`app/api/`** — thin FastAPI routes calling services. A blocked step returns
  **409**; a missing resource returns **404**.
- **`app/pipeline/`** — OCR and PII masking (`ocr.py`, `pii.py`).
- **`app/control_plane/`** — Plane C. Keep separate; it may import domain
  types, but case workflows never import control-plane internals.

## Workflow status (audit of 26 November 2026)

| Workflow | Status | Notes |
|---|---|---|
| Filing / intake | Built | `POST /complaints/intake`, grounds, reference data. |
| Evidence hash / OCR / PII | Built | Hash + timestamp; low-confidence OCR held for human review. |
| Ledger / reconciliation | Built | Exact `Decimal`, unaccounted funds, verify path. |
| Orders / certificates | Built | Role-guarded orders, KSh 100,000 cap, good-standing certificates. |
| Audit / mock sync | Built | Hash-chained audit; `/sync` outbox is manual. |
| Screening / jurisdiction | Built | Structured decision record with named human guard and role check; audit + mock outbox event on each decision; generic `/guards` rejects the jurisdiction flag. |
| Notice + right of reply | Built | 14-day response deadline, proof of service, advocate reply, approved extensions and human-reviewed reply; investigation requires a reviewed reply. |
| Investigation findings | Built | Structured findings record with named human guard + role check, no-case path requiring a no-case finding, config wording/grounds marked TO CONFIRM, audit + outbox events; recorded no-case blocks charge filing. |
| ADR terms / breach | Partial | States exist, no terms / mediator / breach record. |
| Charges / charge sheet | Built | Evidence-linked count drafts with config provision wording, named human guards for filing, audit + outbox events; generic `/transitions` requires a draft. |
| ADT hearing detail | Partial | Plea/ruling states, no hearing date / exhibits / ruling upload. |
| Sanction / disposal | Built | Structured tribunal sanction record with ruling guard, role check, config wording/limits and audit + outbox; appeal window requires a recorded sanction. |
| Enforcement / recovery | Built | Recovery records with exact-Decimal satisfaction against sanctions, named human guard + role check for contempt referrals, audit + outbox events; generic `/transitions` requires an enforcement record before `close`. |
| 14-day appeal | Built | Timely appeal filing against the case deadline, human-guarded stay and outcome records with role checks, config wording marked TO CONFIRM, audit + outbox events; `close` requires an outcome once an appeal is filed. |

## Rules for coding agents

1. Follow the dependency rule above. Thin API routes; orchestration in services.
2. Every legal decision stays behind a **named human guard flag** and a role
   check. Never let a generic guard endpoint bypass role checks.
3. Every state change writes a hash-chained audit entry **and** emits a
   mock-adapter outbox event.
4. Keep statutory periods, thresholds and official names as config values
   marked **to confirm**; never hardcode them into domain rules.
5. Never change the `state_machine.py` or `ledger.py` contracts without asking.
6. Preserve uncommitted user work. Do not overwrite or discard local changes.
7. Run `python -m pytest -q` before and after changes. `python3` is not
   available on this Windows machine; use `python`.

## Work sequence

- **Step 1** — audit only, no code changes; rank gaps for a 4-minute demo.
- **Step 2** — restructure PR only: move files, fix imports, tests pass before
  and after. No features, no behaviour changes.
- **Step 3** — build one missing workflow at a time:
  1. failing tests first;
  2. domain (pure), then service, then API route;
  3. audit entry + mock-adapter event for each state change;
  4. named human guard for every legal decision;
  5. statutory values in config marked "to confirm".

Stop after each workflow, show test results, and wait for the user's go-ahead.

Demo priority order: right of reply, jurisdiction check, charge-sheet draft,
sanction, enforcement, appeal, investigation findings, ADR terms, ADT detail.

## Local commands

```
python -m pytest -q
npm --prefix web run build
uvicorn app.api:app --reload
```
