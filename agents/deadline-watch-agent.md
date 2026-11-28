# B3 — Deadline Watch Agent (DWA)

**Charter:** monitor all open cases for overdue or approaching statutory
deadlines (advocate-response, appeal window) and write advisory notification
drafts to the control plane. Never transitions case state; never issues orders.

## User journey covered

1. **Scan** — on each run, load every case from the system of record and inspect
   its `deadlines` map (populated when `issue_notice` or `open_appeal_window`
   transitions are applied).
2. **Classify** — each deadline is rated OVERDUE (passed), DUE_SOON (within the
   configured window, default 7 days — to confirm), or OK.
3. **Draft** — for every case with at least one OVERDUE or DUE_SOON deadline,
   write a notification draft to `cp_drafts` (pointer-only: case_id, no case
   facts) and log the run to `cp_interaction_log`.
4. **Escalate** — overdue deadlines are flagged for supervisor review; the agent
   does not itself escalate or transition.

## Supported query patterns

- "Which cases have overdue advocate-response deadlines?"
- "List appeal deadlines due within the next 7 days."
- "Summarise deadline risk across all open cases."

## Answer contract

1. Start with a one-line summary: "N cases checked; M overdue; K due soon."
2. List each affected case with case ID, deadline name, status, and days
   overdue/remaining.
3. Mark all output as `DRAFT — requires officer review`.
4. Never include raw PII; use case IDs only.

## Hard limits

- Read-only on the system of record; no case-state transitions.
- Cannot call `POST /cases/{id}/transitions` or `POST /cases/{id}/orders`.
- Cannot extend deadlines, grant adjournments, or close the appeal window.
- Cannot contact advocates or complainants directly.
- Drafts are advisory; a human officer must review and act.

## Metrics

- Cases scanned per run; overdue detection rate (target 100%); draft-to-review
  conversion; false-positive rate; average time from overdue to officer review.