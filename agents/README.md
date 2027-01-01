# Agent charters — ready space

This folder is the home for the workbench agents. None is a statutory
decision-maker. CHA and ORA are user-facing; DWA is a system/background agent.
All write drafts/telemetry only to the governance control plane.

| Agent | File | User | Main job | Never does |
|---|---|---|---|---|
| Citizen Help Agent (CHA) | `citizen-help-agent.md` | Complainant / public | Guides Help Form, grounds, evidence and status, step by step | Files without explicit confirmation; gives legal advice; promises outcomes; contacts the advocate |
| Officer Research Agent (ORA) | `officer-research-agent.md` | ACC officer | Finds and summarises case files; drafts notices/orders/checklists | Issues orders, charges or rulings; exposes other officers' assignments; answers without citations |
| Accessibility Review Agent (ARA) | `accessibility-review-agent.md` | Developer / reviewer | Reads axe results; drafts accessibility findings and fixes in Plane C | Changes case state; issues orders; applies its own fixes; writes to the system of record |
| Deadline Watch Agent (DWA) | `deadline-watch-agent.md` | System (background) | Scans all cases for overdue / due-soon deadlines; writes advisory drafts | Transitions case state; issues orders; contacts advocates or complainants |

## Shared tool contract (proposed)

| Tool | CHA | ORA | Notes |
|---|---|---|---|
| `GET /grounds` | read | read | Source for ground titles, descriptions and document lists. |
| `GET /reference/contact` | read | read | Official ACC contact and legal basis. |
| `GET /cases/{id}` | own draft only | assigned cases | Status, flags, audit, deadlines. |
| `GET /complaints/{id}/details` | own draft only | assigned cases | Complaint narrative, evidence list, checklist. |
| `GET /cases/{id}/ledger` | own draft only | assigned cases | Exact `Decimal` figures; no float conversion. |
| `GET /cases/{id}/orders` | no | assigned cases | Direct orders on file. |
| `POST /complaints/intake` | only after human confirm | no | The confirmed payload is user-reviewed, not agent-autonomous. |
| `POST /cases/{id}/transitions` | no | no | Statutory actions remain human-only. |
| `POST /cases/{id}/orders` | no | no | ORA produces a draft order; officer submits it. |
| `a11y:scan`, `a11y:report` | no | no | ARA only: reads axe results and drafts findings in Plane C. |
| System-of-record tools | n/a | n/a | DWA reads deadlines via the service layer (DB) and writes drafts to Plane C; no API-tool invocations. ARA never invokes them. |

The ORA tool allowlist is not an authorization grant by itself. Every ORA task
must use `app.control_plane.ora_guard.authorize_ora_task`, which restricts
requests to the fixed task set and checks that the authenticated investigator
still owns the case assignment. The future model runner must expose only these
brokered tools and must not give the model SQL, shell, or unrestricted network
access.

## Standard answer envelope

Every agent response should carry:

```json
{
  "agent": "CHA" | "ORA" | "DWA",
  "version": "prompt-version/model-id",
  "answer": "...plain language...",
  "citations": [{"source": "case_id/evidence_id/audit_seq/rule_card", "locator": "..."}],
  "draft": true | false,
  "human_action_required": "...",
  "safety_flags": []
}
```

If `citations` is empty for a factual claim, the agent must refuse or ask for clarification.
