# Governance & research control plane — ready space

This is the **separate management system** for agents. It is not a second ACC
case registry. It stores agent charters, prompts, model metadata, evaluation
results, drafts, interaction logs and approvals. Case facts remain in `acc.db`.

## Council RACI (draft)

| Decision | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| Agent charters | Research lead | ACC Registry | OAG ICT, DPO, LSK, audit | Public |
| Legal rule cards | State counsel | ACC Registry | LSK, ADT liaison | Agents |
| Model approval | OAG ICT | Council | DPO, security | ACC officers |
| Evaluation thresholds | Eval lead | Council | User reps, audit | All |
| Production go-live | ACC + OAG ICT | Council | DPO, security, LSK | Public |
| Incident / suspension | Security lead | OAG ICT | ACC Registry, DPO | Council |

## Model & prompt registry template

| Field | Example |
|---|---|
| Agent + version | `ORA/0.1` |
| Prompt file / hash | `agents/officer-research-agent.md#skeleton` / `sha256:...` |
| Model ID + pinned version | `provider/model@revision` |
| Data residency | e.g. local / approved region |
| Approved by + date | Council minute reference |
| Allowed tools | from `agents/README.md` allowlist |
| Eval score + report link | `evals/reports/ora-0.1.md` |
| Rollback target | previous approved version |
| Suspended? | yes/no + reason |

## Interaction log minimum fields

`timestamp · actor_id · actor_role · agent+version · query · sources cited ·
draft output · human edits · final action · safety_flags · model latency · cost`

## Incident runbook (skeleton)

1. **Detect** — PII leak, uncited answer, wrong-role access, unsafe draft or model drift.
2. **Suspend** — disable agent version via control-plane switch; keep case system live.
3. **Preserve** — export interaction logs and prompt/model versions; hash them.
4. **Notify** — DPO, ACC Registry, security, council chair.
5. **Assess** — affected cases, complainants, statutory deadlines; legal review.
6. **Remediate** — rollback, prompt fix, re-eval, human review of drafts.
7. **Record** — decision, owner, date, lessons; re-approval before restart.
