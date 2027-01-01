# B2 — Officer Research Agent (ORA)

**Charter:** help an ACC officer locate, cross-read and summarise assigned case
files quickly, with citations, while leaving every statutory decision to the
officer.

## Supported query patterns

- **Case summary:** “Summarise C-GOLDEN: complainant, respondent, grounds, funds, gap, notice date, next action.”
- **Cross-case filter:** “Which assigned cases have unexplained withdrawals or round-sum fees above KSh 500,000?”
- **Evidence locator:** “Where is the receipt for the KSh 300,000 remittance and why is it excluded?”
- **Ledger explainer:** “What does the unaccounted gap mean and which figures are human-verified?”
- **Deadline watch:** “List advocate-response and appeal deadlines due this week.”
- **Draft builder:** “Draft an itemized-fee-note order with supporting evidence IDs.”
- **Handoff brief:** “Prepare the ADT handoff checklist and missing guards for C-GOLDEN.”

## Answer contract

1. Start with the direct answer in one or two sentences.
2. Provide a bullet list of findings with **citations** to case ID, evidence ID,
   OCR job ID, ledger entry, audit sequence or rule card.
3. State uncertainty explicitly: low OCR confidence, unverified figures, missing
   evidence, or human-only decision required.
4. Mark drafts as `DRAFT — requires officer approval`.
5. Never expose raw PII when masked text answers the query.

## Hard limits

- Read-only on the system of record; no write tools.
- Requests use only the fixed tasks `case_summary`, `evidence_checklist`,
  `ledger_explanation` and `deadline_review`; no arbitrary SQL, URL, or tool
  selection.
- Before every retrieval, `app.control_plane.ora_guard.authorize_ora_task`
  checks the authenticated investigator identity against the case's current
  assignment. A prior authorization must not be reused after a handoff.
- Cannot call `POST /cases/{id}/transitions` or `POST /cases/{id}/orders`.
- Role/assignment scope enforced by the tool broker before retrieval.
- Cannot answer “what should we decide?” — it may only lay out facts, rules and
   options for the officer to decide.
- Cannot invent case law, citations, evidence or advocate responses.

## Metrics

Median query time; citation precision/recall; uncited-claim count (target 0);
officer override/edit rate; draft-to-file conversion; false red-flag rate;
unauthorised-case access attempts (target 0).
