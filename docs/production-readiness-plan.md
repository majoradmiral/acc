# Production storage and citizen portal plan

This is a staged readiness plan, not a production approval or a claim of Data
Protection Act compliance. The current workbench is a local prototype:
`acc.db` is its single source of truth, demo identities are selectable, agency
adapters are local mocks, and outbox processing is manually invoked. Do not
put live complaint or evidence data online until the go/no-go gates below are
approved.

## Principles and current constraints

- Keep authoritative case facts in Plane A. Do not create a second complaint
  database in the portal, AI service, vector index, or monitoring platform.
- Preserve officer control over all legal decisions. Any AI output is advisory,
  reviewable, attributable, and must not change case state.
- Do not send complaint text, evidence, or identifiable metadata to an external
  model or service without documented privacy/security approval, a reviewed
  processor agreement, and a defined retention and deletion path.
- Keep the current SQLite + local-mock setup usable for development and demos.
  Production storage is a separate deployment phase, not a reason to add
  PostgreSQL, Redis, Supabase, or hosted AI dependencies to the prototype now.
- Statutory periods, retention rules, official routing, hosting region, and
  lawful processing basis require confirmation by ACC and qualified Kenyan
  privacy/legal advisers.

## Review of the proposed streaming stack

The proposed diagram is a useful future deployment sketch, but the full stack
is not the best next step for this workbench. The ACC workflow is case intake,
evidence, officer review, and accountable decisions—not public-hearing video,
citizen incident broadcasting, or procurement-feed analytics. The smallest
credible path is to preserve the working modular application and add managed
infrastructure only to meet approved deployment requirements.

| Proposed component | Recommendation | Reason / boundary |
|---|---|---|
| Next.js + Tailwind portal | Keep the existing React/Vite portal for the demo; do not migrate frameworks now. | There is no demonstrated Next.js requirement. A future public portal can use the existing frontend or a separately justified replacement. |
| FastAPI gateway | Keep FastAPI and the service/domain boundaries. | It already serves the case workflows and remains the only entry point to case records. |
| Edge PII masker | Keep local masking for derived OCR text, but do not treat masking as a substitute for access control. | Original evidence is a legal record and must remain intact under approved retention/access rules. Masked derivatives are for limited internal use; never send raw evidence to an external model by default. |
| Upstash Redis / Pub/Sub | Defer. Use the transactional outbox as the durable integration queue. | Pub/Sub alone is not a durable delivery guarantee. The new local processor demonstrates retry behavior without adding a vendor or another data path. Add a durable broker only after measured throughput or deployment needs justify it. |
| Groq / Deepgram / live media | Exclude from the current scope. | External inference introduces processor, retention, transfer, and disclosure questions; public livestream ingestion does not advance complaint handling. |
| PostgreSQL | Target for an approved hosted phase, after identity, residency, backup, and migration decisions. | Replace SQLite with one authoritative database; do not dual-write or leave a second case store behind. |
| pgvector / legal RAG | Defer until a legally reviewed corpus and retrieval use case exist. | Use only approved authoritative sources; do not index confidential case documents or rulings by default. Any generated answer remains advisory and cited for officer review. |
| SHA-256 audit chain | Keep the existing hash-chained audit and outbox. | It makes alteration detectable, not impossible; back it with restricted database roles, independent backups, verification, and incident procedures. |
| SSE / WebSockets | Defer staff SSE; use request/response and refresh after actions for now. | The existing bearer-token demo and single-process deployment do not yet justify another connection/authentication path. If later needed, send refresh signals or allowlisted milestones—not case facts as a second source of truth. |

The practical target shape is therefore:

```text
Staff / future citizen portal
        │ HTTPS, authenticated narrow API
        ▼
FastAPI routes → services → domain
        ├── PostgreSQL: sole authoritative case store + audit + outbox
        ├── Private encrypted object storage: evidence bytes
        ├── Local/approved OCR: masked derivative, confidence, provenance
        └── Outbox worker → explicitly approved, idempotent adapters
```

The current local equivalent is already runnable as React/Vite + FastAPI +
SQLite + local evidence files + mock adapters. The goal of this plan is a
controlled evolution of that system, not an immediate replacement with every
technology in the diagram.

## Staged implementation

### 0. Governance and data-protection approval

Before handling live data:

- Inventory each personal-data field, purpose, recipient, retention period,
  access role, and deletion/archive path across forms, evidence, audit, logs,
  backups, and support tools.
- Obtain ACC/legal approval for the lawful basis, complainant notices, rights
  handling, retention schedule, breach response, any required impact assessment,
  hosting location, and any cross-border processing.
- Define whether a privacy officer or other designated official must review the
  system and record the approval and review date.
- Confirm procurement and security requirements for every hosting, identity,
  email, OCR, analytics, and AI processor.

**Gate:** documented data-flow and risk review approved; no unresolved external
data processor or retention decision.

### 1. Production identity and authorization

- Replace selectable demo roles with ACC-approved identity management,
  multi-factor authentication for staff, session expiry/revocation, and secure
  secret/key rotation.
- Enforce least privilege in the API using verified division, case assignment,
  and named actor identity. Do not trust actor names or roles from request
  bodies.
- Add object-level authorization tests for every case, attachment, queue, audit
  record, and export. Test cross-case and cross-division denial.
- Design citizen identity verification separately. The citizen API must expose
  only an explicit allowlist of public-safe milestones for cases the verified
  citizen owns or is authorized to represent.
- Keep internal investigation notes, advocate replies, evidence contents,
  officer identities where restricted, and other parties' information out of
  citizen responses.

**Gate:** independent authorization review and automated negative access tests
pass; demo login is disabled in the production configuration.

### 2. Relational database and audit continuity

- Select a managed PostgreSQL deployment only after hosting, residency,
  encryption, backup, availability, and operational requirements are approved.
- Migrate through versioned, repeatable migrations. Keep one authoritative
  production database; do not dual-write SQLite and PostgreSQL.
- Carry case state, evidence metadata, assignments, workflow records, audit
  hashes, and the outbox into the same transactional boundary where required.
- Specify append-only audit permissions, key management, integrity verification,
  backup retention, restore testing, recovery objectives, and documented
  incident procedures. A hash chain is tamper-evident, not by itself immutable.
- Test a migration and restore using synthetic fixtures, then rehearse
  cutover/rollback without exposing production data to development systems.

**Gate:** reviewed migration, successful restore rehearsal, verified audit
continuity, and named database operations owner.

### 3. Private evidence storage

- Store evidence in a private encrypted object store; retain the authoritative
  object identifier and SHA-256 digest in Plane A.
- Restrict object access to an authorized backend service. Use short-lived,
  narrowly scoped downloads only when approved; never publish evidence URLs.
- Validate file size, content type and file signatures; quarantine uploads and
  scan for malware before staff access. Do not execute active document content.
- Define evidence retention, legal hold, deletion, backup expiry, and integrity
  verification procedures with ACC/legal approval.
- Keep raw OCR text out of logs, analytics, prompts, and audit payloads. Store
  only approved masked derivatives and required provenance.

**Gate:** access-control, malware, encryption, retention, and tamper-check
reviews pass with synthetic documents.

### 4. Durable jobs, outbox and operations

- Replace the local mock acknowledgement with separately approved adapters.
  Give each receiver a stable idempotency key and document delivery semantics.
- Run outbox processing as a monitored worker using durable claims, bounded
  retries, dead-letter review, operator alerts, and a controlled replay process.
- Add structured, privacy-filtered logs, health/readiness checks, metrics,
  alert ownership, rate limits, request-size limits, and dependency-failure
  handling.
- Introduce a durable broker only if measured throughput or independent worker
  scaling requires one. Queue messages should contain identifiers and minimal
  routing metadata, not complaint/evidence bodies.
- SSE or WebSocket notifications may carry refresh signals or allowlisted
  milestones only. They must not become a second source of case truth.

**Gate:** duplicate delivery, worker restart, outage, retry, and dead-letter
scenarios pass in a staging environment; operational ownership is assigned.

### 5. Citizen portal pilot

- Build a separately authorized portal against a narrow API projection, not
  direct database or broad staff APIs.
- Provide accessible, plain-language intake in approved languages, explicit
  purpose/privacy notices, a secure draft and submission flow, and a receipt
  containing no sensitive information beyond what is necessary.
- Collect only information required by the approved process. Use a checklist
  for copies of supporting documents and warn users not to submit irreplaceable
  originals.
- Verify the submitter and any authorization to act for another person before
  exposing case status or documents. Avoid account-enumeration leaks in lookup
  and recovery flows.
- Pilot with synthetic data first, then only a formally approved limited cohort.
  Keep status updates to reviewed milestones and make correction/support
  channels clear.

**Gate:** privacy, accessibility, security, ownership/representation, and
operational support reviews pass before live pilot data is enabled.

### 6. Optional AI assistance

AI is not a prerequisite for production intake or case processing. If approved:

- Start with an offline evaluation on synthetic documents using
  `python -m evals.run_ocr_pii_eval`; this measures PII masking and amount
  preservation only, not OCR accuracy or legal correctness.
- Complete a separate model/vendor and privacy review. Prefer a deployment
  whose data retention, training use, processing location, access controls, and
  deletion behavior are contractually and technically verified.
- Minimize input, mask identifiers before inference where feasible, and never
  treat model output as a jurisdiction finding, legal advice, priority decision,
  charge, sanction, or other statutory determination.
- Show source evidence and uncertainty to a named officer. Record model/version,
  prompt/template version, and human review outcome without duplicating case
  facts into an agent database.

**Gate:** synthetic evaluation thresholds, human-review workflow, approved
processor terms, and monitoring/rollback plan are accepted before a limited
staff pilot.

## Explicitly deferred

No Supabase migration, pgvector corpus of real rulings, Redis/Upstash broker,
Groq/Deepgram integration, public live-stream ingestion, automated legal
triage, or public citizen case lookup is included in the current demo. Each
requires a separate scope, privacy/legal approval, threat model, and tested
operational owner.
