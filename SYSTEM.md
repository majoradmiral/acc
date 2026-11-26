# ACC System Design

This document maps the Advocates Complaints Commission (ACC) process to the
implemented workbench. It is a local, deterministic demonstration system; the
agency adapters emit mock outbox events and are not live government connections.

## Legal basis and mandate

The system records the ACC as a statutory department in the Office of the
Attorney General established under **Section 53(1) of the Advocates Act
(Cap. 16)**. This text is served by `GET /reference/contact` and shown in the
web workbench under **Grounds & documents**.

The mandate is implemented as case capabilities:

| ACC mandate | Implementation |
|---|---|
| Receive and investigate complaints against advocates, firms and staff | `POST /complaints/intake` creates a case; `POST /cases/{id}/transitions` moves it through review, notice and investigation. |
| Facilitate reconciliation through IHADR | `refer_adr`, `settle` and `adr_failed` transitions in `app/state_machine.py`. |
| Issue direct orders | `POST /cases/{id}/orders` with surrender of funds/property, itemized fee note, account inspection, compensation or reimbursement. |
| Prosecute before the Advocates Disciplinary Tribunal | `file_charges`, `take_plea`, `determine`, appeal-window and closure transitions, guarded by human sign-off flags. |
| Vetting and public outreach | `POST /certificates` issues Certificates of Good Standing; `GET /grounds` and `GET /reference/contact` provide public guidance. |

## Complaint journey

1. **Submit the formal complaint.** `POST /complaints/intake` captures the
   complainant, respondent advocate/firm, one or more grounds, a narrative
   summary, the remedy requested and any amount claimed. Validation is in
   `app/complaints.py:Complaint.validate()`.
2. **Attach evidence.** `POST /cases/{id}/evidence` stores raw bytes under
   `uploads/{case_id}/` with a SHA-256 hash and UTC timestamp. OCR runs
   best-effort; extracted text is PII-masked and low-confidence figures are
   excluded from financial reconciliation until a named officer verifies them.
3. **Review and investigation.** Registry confirms jurisdiction, an investigator
   approves and issues the notice to the advocate, then begins investigation.
   The 14-day advocate response deadline is set automatically in the case
   record.
4. **Resolve or prosecute.** The investigator may refer suitable matters to
   IHADR, or a prosecutor may file charges after the ledger and charge-sheet
   guards are satisfied. Serious matters proceed to plea, ruling, appeal window
   and closure.
5. **Track.** `GET /cases` and `GET /complaints/{id}/details` power the case
   list and complaint panel; every transition is recorded in a hash-chained
   audit log that can be checked with `Case.verify_audit()`.

## Direct-order limits

`app/complaints.py:ORDER_INFO` defines which roles may issue each order.
Compensation and reimbursement require an amount and are capped at
**KSh 100,000** (`COMPENSATION_LIMIT`). The API returns HTTP 400 when a request
exceeds the cap or uses the wrong role. Surrender of undisputed client funds,
surrender of property, itemized fee notes and account inspection do not require
an amount.

## Supporting documents by ground

`GROUND_INFO` in `app/complaints.py` lists the documents normally expected for
each ground. The union of those documents plus the baseline Help Form, identity
proof and agreement is returned by `GET /grounds` and by complaint details as
`required_documents`. The web workbench displays this as a checklist alongside
the files actually on a case.

## Public information

`GET /reference/contact` returns the official address, postal address,
telephone numbers, email and portal from the ACC contact details. The web
**Grounds & documents** section presents this together with the grounds guide
and a short public explanation of the advocate–client relationship (written fees,
itemized bills, accounting for client money and release of files).

## Data storage

SQLite (`acc.db` by default) stores cases, complaint details, evidence metadata,
ledger entries, OCR jobs, direct orders, good-standing certificates and mock
integration outbox events. `app/seed.py` loads four benchmark cases
(`C-GOLDEN`, `C-B`, `C-C`, `C-IHADR`) with complaint details for demonstration.
