# Week 1 Demo — ACC Case Workbench

**Target:** 4 minutes. Run twice in a row from a clean start with no errors. Record a backup screen capture of a clean run.

## Clean start (one command)

From repo root:

```bash
docker compose up --build
```

- API: http://127.0.0.1:8000
- Web: http://127.0.0.1:5173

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
| 0:00–0:20 | Speaker 1 | Open workbench. Explain this is a prototype, not an official government site. Show role switcher and seeded cases. | C-GOLDEN, C-B, C-C visible; role switcher has Complainant/Registry/Investigator/Prosecutor/Tribunal. |
| 0:20–1:05 | Speaker 2 | Select **C-GOLDEN**. Show complaint, evidence hashes/timestamps, ledger card. Point out received 4,500,000, accounted 1,200,000, unaccounted gap 3,300,000. | Gap is deterministic from ledger entries, not AI-generated. |
| 1:05–1:45 | Speaker 1 | Show low-confidence/needs-review behavior on **C-B**. Explain OCR below confidence threshold is held out of totals. Verify the pending receipt as a named officer. | Before verify: gap excludes unverified amount and Needs Review is shown. After verify: totals update and review clears. |
| 1:45–2:20 | Speaker 2 | Show **C-C** as redirected/out-of-mandate. Show guard/blocked action behavior on C-GOLDEN: attempt charge-related action before required human approvals and read missing guards. | System explains why action is blocked; no silent bypass. |
| 2:20–3:10 | Speaker 1 | Show evidence tamper check: click Verify integrity on an evidence item. Explain SHA-256 recorded at upload and recomputed from stored bytes. Open sync drawer. | Integrity badge shows verified/tampered; sync drawer shows mock agency events (eCitizen/OAG/LSK/Judiciary as emitted). |
| 3:10–3:45 | Speaker 2 | Show audit/timeline and role-scoped controls. Close with key message: officers decide, AI assists only in advisory areas, every legal step is guarded and audited. | Audit entries visible; named human guards emphasized. |
| 3:45–4:00 | Speaker 1 | State known limits: mock connectors, prototype auth, statutory values marked TO CONFIRM, mobile camera capture is file-input based (no edge-detection scanner yet). | Clear, credible close. |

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
- [ ] Demo runs twice in a row with no errors; backup recording saved.
