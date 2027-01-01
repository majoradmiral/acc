# ACC Agentic Assistance & Research Plan
### Super Council draft — 26 November 2026

## 0. Reframed brief

**Original instinct:** “We need a ready space for AI agents to help at every step of the Help Form, another agent to help officers query the files they must look into, and probably a separate management system. Research this properly.”

**Reframed system problem:**

> Design a governed, research-backed **agentic assistance layer** around the existing ACC case system. It must (1) guide complainants through intake, grounds selection and evidence preparation step by step, (2) let officers ask natural-language questions across the files they are responsible for and receive cited, role-scoped answers, and (3) be managed by a **separate governance/research control plane** — while the current FastAPI/SQLite workbench remains the single authoritative system of record for cases.

This is **not** a second complaint registry. Building a parallel case database would create conflicting truths, duplicate PII and audit gaps. The control plane stores prompts, evaluations, logs, drafts and approvals; it holds **pointers** to cases, not competing case data.

---

## 1. Super Council — decision body

| Seat | Role in the council |
|---|---|
| ACC Registry / state counsel | Data owner; defines statutory workflow and what agents may suggest. |
| OAG ICT + Data Protection Officer | Identity, access, hosting, retention, Kenya Data Protection Act compliance. |
| LSK / Advocate representative | Natural justice, professional-conduct accuracy, advocate-side fairness. |
| Judiciary / ADT registrar liaison | Handoff format for charges, pleas and rulings. |
| Internal audit + records management | Hash-chained audit, evidence integrity, disposal schedules. |
| Security / red-team | Prompt injection, PII leakage, model abuse, incident response. |
| Accessibility + civil society + user reps | Plain language, Kiswahili, disability access, low-bandwidth reality. |
| Research/evaluation lead | Owns the eval harness, pilots and go/no-go evidence. |

**Council decision rights:** approves agent charters, model registry, evaluation thresholds, pilots and production go-live. ACC officers retain all statutory decisions. Agents are advisory only.

---

## 2. Non-negotiable principles

1. **Statutory primacy** — Section 53(1) Advocates Act (Cap. 16) defines ACC power. No agent registers, redirects, issues notice, orders, charges, settles or certifies.
2. **Human sign-off** — every consequential act keeps the existing role/guard checks and hash-chained audit in `app/state_machine.py`.
3. **One source of truth** — `acc.db` / FastAPI remains authoritative. Agents read via API; write only drafts to the control plane.
4. **Cite or refuse** — every agent answer must name case ID, evidence ID, OCR job, ledger entry or audit sequence. No citation → no answer.
5. **Mask before indexing** — use `app/pii.py` output (`masked_text`) for retrieval; raw files stay in `uploads/` under access control.
6. **Least privilege** — citizen agent sees only its own draft; officer agent sees only cases assigned to that officer's role; governance plane sees metadata and logs, not raw PII.
7. **Explainable and contestable** — plain-language reasons, visible “draft — not a decision” labels, correction and override paths logged with actor ID.
8. **Equity by design** — English + Kiswahili, plain language, screen-reader support, low-bandwidth and assisted-kiosk paths.
9. **Offline/deterministic fallback** — local demo engine works without external AI; approved models are versioned and revocable.
10. **Research before scale** — no production rollout without eval data and council sign-off.

---

## 3. Current state → gap analysis

**Exists today**

- FastAPI + SQLite workbench: cases, complaints, evidence hashes, OCR/PII jobs, client-funds ledger, direct orders, certificates, mock agency outbox.
- React workbench: intake form, case list, role-based actions, guidance/contact, good-standing flows.
- Role/flag guarded state machine with hash-chained audit.
- `SYSTEM.md` mapping the ACC mandate to implementation.

**Left out**

- No conversational help at any step of the Help Form or evidence bundle.
- No cross-case natural-language query for officers.
- No knowledge base of statute/rules/guidance with citations.
- No retrieval index, prompt registry, model registry or eval harness.
- No multilingual or assisted-channel experience.
- No agent governance, override log, incident runbook or cost/latency monitoring.
- No research artifacts: legal memo, personas, threat model, dataset catalog, pilot protocol.

---

## 4. Target architecture — three planes

```
┌───────────────────────────────────────────────────────────────┐
│ PLANE C: AGENT GOVERNANCE & RESEARCH CONTROL (separate system) │
│ charters · prompts · models · tools · evals · logs · approvals │
│ holds drafts/pointers only — NO case data duplication          │
└───────────────┬─────────────────────────────┬─────────────────┘
                │ read via API                │ drafts/approvals
┌───────────────▼──────────────┐   ┌──────────▼──────────────────┐
│ PLANE B: ASSISTANCE AGENTS   │   │ PLANE A: SYSTEM OF RECORD    │
│ B1 Citizen Help Agent (CHA)  │──▶│ existing FastAPI + SQLite    │
│ B2 Officer Research Agent    │   │ workbench: cases, evidence, │
│    (ORA)                     │   │ ledger, orders, audit        │
└───────────────┬──────────────┘   └─────────────────────────────┘
                │
        citizen / officer channels
```

### B1 — Citizen Help Agent (“Help Form Copilot”)

**Purpose:** help a complainant finish correctly, at their pace, in their language.

- Walks the five intake sections: complainant, respondent, grounds, summary/remedy, evidence.
- Explains each ground in plain language using `GET /grounds`; never decides whether conduct is misconduct.
- Converts the complainant's own words into a structured summary they can edit and approve.
- Produces the exact document checklist from `required_documents` and explains why each item matters.
- Explains status and deadlines after filing using `GET /cases/{id}` and complaint details.
- Reminds the user what happens next (registry review → advocate notice → investigation → IHADR/ADT).
- Escalates to a human registry officer on ambiguity, jurisdiction doubt or distress.

**Hard limits:** no legal advice, no promise of outcome, no auto-submit, no contact with the advocate, no disclosure of another complainant's data, no request for unnecessary ID data.

### B2 — Officer Research Agent (“Case File Query Copilot”)

**Purpose:** reduce time spent finding and cross-reading files.

Example queries it must answer with citations:
- “Show cases where undisputed client funds remain unremitted for more than 30 days.”
- “Which files for Advocate X have low-confidence OCR figures still pending verification?”
- “Summarise C-GOLDEN: funds in, funds out, gap, notice date and missing guards before charges.”
- “Draft the itemized-fee-note order for this case with the supporting evidence IDs.”
- “List deadlines this week and the officer responsible.”

**Capabilities:** case summary, cross-case filter, evidence locator, ledger/red-flag explainer, deadline watch, draft notice/order/charge checklist, handoff brief for ADT.

**Hard limits:** read-only on the system of record; draft outputs are clearly marked; no filing, issuing, determining or closing; no uncited answer; cannot view cases outside the officer's assignment; cannot expose raw PII where masked text suffices.

### C — Agent Governance & Research Control Plane

Separate service/repository area, not a second ACC database:

- **Agent charters** — purpose, allowed tools, forbidden acts, escalation path.
- **Prompt & model registry** — version, provider, data residency, approval date, rollback.
- **Tool broker** — per-agent allowlist (`GET /cases`, `GET /grounds`, `POST /complaints/intake` only via human-confirmed draft, etc.).
- **Eval harness** — golden sets, citation checks, PII leak checks, role-boundary tests.
- **Interaction log** — query, retrieved sources, output, human edit/override, actor, timestamp.
- **Incident/change control** — suspension switch, rollback, review board, model cards.
- **Research tracker** — questions, datasets, experiment results, go/no-go decisions.

---

## 5. Ready workspace in this repository

| Path | Purpose |
|---|---|
| `PLAN.md` | This council plan and decision log. |
| `agents/README.md` | Agent charters index and shared tool contract. |
| `agents/citizen-help-agent.md` | B1 specification, prompts, boundaries, metrics. |
| `agents/officer-research-agent.md` | B2 specification, query patterns, boundaries, metrics. |
| `governance/README.md` | Council RACI, model/prompt registry template, incident runbook. |
| `research/README.md` | Research questions, methods, ethics, dataset catalog template. |
| `evals/README.md` | Golden-set design, metrics, harness outline. |

Implementation code remains under `app/` and `web/`; agent code should live under a future `control_plane/` package so the separation is visible.

---

## 6. Research programme — “best research possible”

| ID | Workstream | Key question | Method | Output |
|---|---|---|---|---|
| R1 | Legal/doctrinal | What exactly may ACC order, and where are the boundaries? | Review Advocates Act, LSK Code, ADT rules, Evidence Act, Data Protection Act 2019, limitation/appeal rules. | Legal memo + machine-readable rule cards. |
| R2 | User research | Where do complainants stall or mis-file? Where do officers lose time? | Interviews, journey mapping, contextual inquiry, diary study with registry/investigators. | Personas, service blueprint, pain-point ranking. |
| R3 | Evidence & retrieval | Can masked OCR text support reliable citation? | Corpus of receipts, statements, court filings; measure OCR confidence, masking, chunking and retrieval. | Dataset catalog + retrieval eval. |
| R4 | Safety & abuse | Can uploaded documents or users hijack the agents? | Red-team prompt injection in PDFs, phishing-style prompts, PII extraction attempts. | Threat model + safety report. |
| R5 | Human factors | When does assistance become harmful automation? | Wizard-of-Oz pilot, think-aloud, override logging. | Interaction patterns + escalation rules. |
| R6 | Impact | Do agents improve access and speed without worsening justice outcomes? | Controlled pilot; compare intake quality, query time, overrides, appeals. | Go/no-go impact report. |
| R7 | Comparative design | What should integrate with eCitizen, LSK roll, OAG registry, CTS? | Interface review and legal/data-sharing assessment. | Integration register (mock → real gates). |

### Success metrics

| Area | Metric | Target direction |
|---|---|---|
| Intake | Help Form completion without officer intervention | ↑ |
| Intake | Share of complaints with correct ground + complete document checklist | ↑ |
| Officer | Median time to answer a case-file query | ↓ |
| Retrieval | Citation precision/recall at k | ↑ |
| Trust | Uncited claims in eval set | 0 |
| Safety | PII leakage incidents | 0 |
| Human control | Agent drafts accepted unchanged vs edited/rejected | logged, reviewed |
| Equity | Task completion across language, disability and low-bandwidth cohorts | parity |
| Justice | Appeal/reversal rate and time to advocate notice | monitored, not gamed |
| Operations | Cost and latency per assisted interaction | within approved budget |

---

## 7. Important left-out details — risk register

| Gap | Why it matters | Proposed handling |
|---|---|---|
| Jurisdiction boundary / redirect | Some complaints belong to LSK, courts, police or other regulators. | CHA asks scenario questions, flags “possible out of mandate”, always routes to human for `redirect`. |
| Sub judice / criminal matters | ACC cannot interfere with pending court or criminal process. | Rule cards + mandatory human check before filing or action. |
| Service of notice & proof | 14-day response deadline is meaningless if notice was not served. | Add service channel, proof-of-service and extension events to case record. |
| Evidence originals vs copies | Hash proves integrity of uploaded bytes, not authenticity. | Record source, custody and human verification; never claim more than hash proves. |
| OCR confidence limits | Low-confidence figures are excluded, but 0.90 is a threshold, not truth. | Keep human verification path (`/ledger/{id}/verify`) and show confidence to officers. |
| Privilege & third-party PII | Files may contain privileged or third-party information. | Mask before indexing; role-scope original access; purpose limitation log. |
| Compensation enforcement | An order is not the same as recovery or satisfaction. | Add satisfaction/recovery status and enforcement handoff; keep KSh 100,000 cap. |
| ADR suitability & breach | Mediation is not automatically appropriate; settlements can fail. | Human `adr_suitability_confirmed_by_human`; record terms and `adr_failed` path. |
| Related complaints / patterns | Repeat conduct against one advocate may need linking. | Officer agent may suggest links; human approves linkage; conflict check required. |
| Natural justice | Advocate must be able to respond before orders/charges. | Notice + response deadline guards remain non-bypassable. |
| Language & literacy | English-only forms exclude many complainants. | Kiswahili and plain-language variants; assisted kiosk/USSD path researched, not assumed. |
| Records retention & DR | Statutory retention, backups and disposal are unresolved. | Council to set schedule; encrypt backups; test restore; log disposal. |
| Model lifecycle drift | An approved model can change or be deprecated. | Pin versions, re-run evals on change, keep rollback and suspension switch. |
| Dual-system risk | Separate management can accidentally become a second case DB. | Control plane stores IDs, drafts, hashes and logs only; audit this in design review. |
| Public transparency | Trust requires aggregate reporting, not case exposure. | Publish anonymised volumes/outcomes; never publish complainant narratives. |

---

## 8. Delivery phases and gates

### Next application stage — real citizen submission and receipt

The current guided form is a local-only demo preview. The next stage makes it
submit a complaint to the authoritative case system and shows a filing receipt
only after the server confirms persistence.

**API and identity gate**

- Define a citizen-facing submission contract before wiring the form.
- Do not use `POST /registry/intake` as the citizen endpoint: it records a
  Registry receipt and is intended for authenticated Registry staff.
- `POST /complaints/intake` is also currently authenticated and requires
  complainant email, phone and grounds. Decide whether to adapt it or add a
  dedicated citizen route, and approve the citizen authentication or identity
  verification approach before exposing it publicly.
- Keep Registry-generated receipt metadata, such as received-by staff identity,
  distinct from citizen-provided complaint answers.

**Submission requirements**

1. Map every submitted field to the approved request schema. A complainant
   selects from approved grounds; the application must not infer legal grounds
   from free text.
2. Validate on the server and persist the complaint/case atomically. Generate
   the case reference and received timestamp on the server; protect against
   duplicate submissions.
3. Return a receipt containing the case reference, received timestamp, and
   initial status. The UI shows the submitted/completed tick only after this
   successful response.
4. On validation, network, or server failure, retain entered answers, show an
   actionable error, and do not display a filing receipt or submitted tick.
5. Do not log raw complaint payloads. Keep public status lookup out of scope
   until a non-guessable, approved identity-verification method is defined.

**Acceptance gate**

- Tests cover successful persistence and receipt, required-field validation,
  server/network failure, and repeated submission without duplicate cases.
- A browser refresh after success does not lose the receipt, and the UI clearly
  distinguishes completed form sections from a complaint accepted by the
  system.
- No public case details are retrievable using only a guessable case reference.

| Phase | Deliverable | Gate to proceed |
|---|---|---|
| 0 — Charter (2 wks) | Council formed, legal memo, threat model, repo scaffold. | Council approval of charters and principles. |
| 1 — CHA prototype (4 wks) | Guided intake + document checklist on current API; eval v1. | No PII leak; all guidance cited; usability pilot passes. |
| 2 — ORA prototype (4 wks) | Read-only cited queries + draft notice/order outputs. | Citation thresholds met; zero uncited claims; role tests pass. |
| 3 — Control plane (4 wks) | Model/prompt registry, logs, overrides, suspension, accessibility pass. | Audit and DPO sign-off. |
| 4 — Controlled pilot (6 wks) | Real users, de-identified cases, impact report. | Go/no-go from council using metrics in §6. |
| 5 — Production hardening | Real adapters only after approval, training, monitoring. | Change-control approval. |

---

## 9. Open decisions for the council

1. Who owns the control plane day-to-day: ACC registry, OAG ICT, or a joint team?
2. Which channels are in scope first: web only, or assisted kiosk / phone / USSD / WhatsApp?
3. May any external model provider process case text? If yes, which data-residency terms are acceptable?
4. Can ORA index raw evidence text? **Recommendation:** no — indexed masked text only; original access via case API under RBAC.
5. How are advocate responses and natural-justice steps represented to the citizen agent without exposing defence strategy prematurely?
6. What are the retention periods for agent logs versus case records?
7. What evaluation score constitutes “safe enough” for officers to rely on drafts?

---

## 10. Immediate next actions

1. Fill `agents/*.md`, `governance/README.md`, `research/README.md`, `evals/README.md` from the templates.
2. Produce R1 legal memo and convert key rules into `rule cards` that both agents cite.
3. Build the first golden set from `C-GOLDEN`, `C-B`, `C-C`, `C-IHADR` plus synthetic variants.
4. Run R4 red-team before any model is connected.
5. Schedule council session to answer §9 and approve Phase 1.
