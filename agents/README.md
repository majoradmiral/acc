# Agent charters — ready space

This folder is the home for the two user-facing agents. Neither agent is a
statutory decision-maker. Both read the system of record through the FastAPI
workbench and write drafts/telemetry only to the governance control plane.

| Agent | File | User | Main job | Never does |
|---|---|---|---|---|
| Citizen Help Agent (CHA) | `citizen-help-agent.md` | Complainant / public | Guides Help Form, grounds, evidence and status, step by step | Files without explicit confirmation; gives legal advice; promises outcomes; contacts the advocate |
| Officer Research Agent (ORA) | `officer-research-agent.md` | ACC officer | Finds and summarises case files; drafts notices/orders/checklists | Issues orders, charges or rulings; exposes other officers' assignments; answers without citations |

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

## Standard answer envelope

Every agent response should carry:

```json
{
  "agent": "CHA" | "ORA",
  "version": "prompt-version/model-id",
  "answer": "...plain language...",
  "citations": [{"source": "case_id/evidence_id/audit_seq/rule_card", "locator": "..."}],
  "draft": true | false,
  "human_action_required": "...",
  "safety_flags": []
}
```

If `citations` is empty for a factual claim, the agent must refuse or ask for clarification.
