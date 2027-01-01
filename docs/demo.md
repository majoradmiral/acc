# Week 1 Demo — ACC Case Workbench

**Target:** 4 minutes. Run twice in a row from a clean start with no errors. Record a backup screen capture of a clean run.

## Clean start (one command)

From repo root:

```bash
docker compose up --build
```

- API: http://127.0.0.1:8000
- Web: http://127.0.0.1:5173

The web root is the applicant portal. Demo sign-in is `/sign-in`;
complainant sample tracking is `/dashboard`; the staff case workbench is
`/staff/workbench`; division management is `/staff/queues`. The role picker is
simulation-only and does not authenticate a real staff member.

The API container seeds `acc.db` only when missing. For a truly clean demo, remove `acc.db`, `acc.db-shm`, `acc.db-wal`, and `uploads/` before starting.

Windows PowerShell clean-start:

```powershell
Remove-Item acc.db, acc.db-shm, acc.db-wal -ErrorAction SilentlyContinue
Remove-Item uploads -Recurse -Force -ErrorAction SilentlyContinue
docker compose up --build
```

## Backup recording

Before live demo, record one clean run (screen + audio) and keep the file locally as `docs/demo-backup-week1.mp4` or an externally stored link. Do not commit large video files.

## 4-minute script (Case A primary, B/C proof points)

| Time | Who | Clicks / narration | Expected result |
|---:|---|---|---|
| 0:00–0:20 | Speaker 1 | Open `/sign-in`, choose Investigator, and enter `/staff/workbench`. Explain this is a prototype, not an official government site. Show the demo role switcher and seeded cases. | C-GOLDEN, C-B, C-C visible; sign-in and role switching are explicitly simulation-only. |
| 0:20–1:05 | Speaker 2 | Select **C-GOLDEN**. Show complaint, evidence hashes/timestamps, ledger card. Point out received 4,500,000, accounted 1,200,000, unaccounted gap 3,300,000. | Gap is deterministic from ledger entries, not AI-generated. |
| 1:05–1:45 | Speaker 1 | Show low-confidence/needs-review behavior on **C-B**. Explain OCR below confidence threshold is held out of totals. Verify the pending receipt as a named officer. | Before verify: gap excludes unverified amount and Needs Review is shown. After verify: totals update and review clears. |
| 1:45–2:20 | Speaker 2 | Show **C-C** as redirected/out-of-mandate. Show guard/blocked action behavior on C-GOLDEN: attempt charge-related action before required human approvals and read missing guards. | System explains why action is blocked; no silent bypass. |
| 2:20–3:10 | Speaker 1 | Show evidence tamper check: click Verify integrity on an evidence item. Explain SHA-256 recorded at upload and recomputed from stored bytes. Open sync drawer. | Integrity badge shows verified/tampered; sync drawer shows mock agency events (eCitizen/OAG/LSK/Judiciary as emitted). |
| 3:10–3:45 | Speaker 2 | Show audit/timeline and role-scoped controls. Close with key message: officers decide, AI assists only in advisory areas, every legal step is guarded and audited. | Audit entries visible; named human guards emphasized. |
| 3:45–4:00 | Speaker 1 | State known limits: mock connectors, selectable demo identities are not authentication, no live case access, statutory values marked TO CONFIRM, mobile camera capture is file-input based (no edge-detection scanner yet). | Clear, credible close. |

## Complainant progress prototype

The complainant dashboard, complaint list/detail, and notices page currently use
synthetic `DEMO-*` examples only. They are not connected to case records, and
the sample dates are not live deadlines. The UI intentionally omits advocate
reply content and documents.

Do not connect these pages to case data until the API verifies the complainant's
identity and case ownership. The current case-list and reply-status endpoints
do not provide that authorization boundary; the future citizen-facing response
must also exclude internal reply details.

## Division handoff walkthrough

The staff-only queue is at `/staff/queues`. Use the Registry demo identity to
record a complaint at `/staff`, then request a transfer from its Registry queue.
Switch to the receiving division's demo identity and accept or reject the
incoming handoff. Acceptance moves the case; rejection leaves it with Registry.
The audit trail and mock outbox record both actions. `SUPERADMIN` can view all
division queues and unassigned benchmark cases, but cannot act on handoffs.
These selectable demo identities are not production authorization.

## Reliable outbox walkthrough

Events created by case workflows remain `PENDING` until the local processor is
invoked. Sign in as `SUPERADMIN`, inspect `GET /outbox/stats`, then call
`POST /outbox/process?limit=10`. Delivery is a local mock acknowledgement only;
no agency is contacted. `GET /events` shows each event's status, attempt count,
safe error label, and delivery/retry timestamps. Failed events use bounded
exponential backoff and become `DEAD_LETTER` after the configured attempt limit.
A superadmin can retry a dead letter with `POST /outbox/{id}/retry`; the action
adds a hash-chained case audit entry and a separate mock outbox event.

## Live staff updates decision

Keep staff queues and the sync/outbox view request-driven for this demo. The
current single-process SQLite prototype has no hosted multi-operator workflow,
and its bearer-token authentication cannot use browser-native `EventSource`
without introducing a different credential transport. SSE would therefore add
deployment and authorization complexity before it proves value. Revisit it
after hosted staff authentication and a demonstrated need for cross-session
queue notifications; do not add Redis just to support the local demo.

## DoD checklist

- [ ] `docker compose up --build` starts API, DB, web from clean checkout.
- [ ] Seeded C-GOLDEN shows KES 3,300,000 gap.
- [ ] C-B low-confidence amount held out of totals until human verification.
- [ ] C-C redirected/out of mandate.
- [ ] Evidence upload shows SHA-256 hash and UTC timestamp.
- [ ] Tamper check detects modified stored bytes.
- [ ] Role switcher works for Complainant, Registry, Investigator, Prosecutor, Tribunal.
- [ ] Guard blocks charge/decision paths until required human approvals; UI shows why.
- [ ] Sync drawer shows mock agency events.
- [ ] A handoff remains with its source division until the receiver accepts; rejection preserves source ownership.
- [ ] Outbox processing updates delivery status and attempt counts without contacting external agencies.
- [ ] Demo runs twice in a row with no errors; backup recording saved.
