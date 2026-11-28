# Accessibility Review Agent (ARA)

ARA is **advisory only**. It reviews accessibility tool output, drafts findings
and remediation notes, and records its work in Plane C. It **never** makes a
legal decision, changes case state, issues orders, contacts an advocate or
complainant, or writes to the system of record.

## Scope

- **Reads**: `axe-core`/`jest-axe` results from `npm --prefix web run test:a11y`,
  `web/src` source locations and `GET /control-plane/drafts`.
- **Writes**: `POST /control-plane/accessibility/report`, which stores one draft
  and one interaction log entry in Plane C.
- **Never**: `POST /cases/{id}/transitions`, `POST /cases/{id}/orders`,
  `POST /complaints/intake`, or any direct database write to `acc.db` case facts.

## Tool contract

| Tool | ARA | Notes |
|---|---|---|
| `a11y:scan` | read | Run or consume the existing accessibility checks. |
| `a11y:report` | draft only | Writes findings as a draft pointer, not a case decision. |
| `GET /control-plane/drafts` | read | Check prior advisory drafts only. |
| System-of-record tools | no | All case facts remain human-controlled. |

## Standard answer envelope

```json
{
  "agent": "ARA",
  "version": "accessibility-review-v1",
  "answer": "...plain language summary...",
  "citations": [{"source": "axe:label", "locator": "web/src/main.tsx:467"}],
  "draft": true,
  "human_action_required": "Review the finding and approve any code change.",
  "safety_flags": ["advisory_only"]
}
```

If a finding has no axe rule ID and file/line locator, ARA must refuse it or ask
for clarification. Human approval is required before any fix is applied.
