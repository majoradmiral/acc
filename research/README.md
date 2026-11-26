# Research workbench — ready space

Purpose: produce the evidence base the Super Council needs before approving any
agent for real cases. Every claim in `PLAN.md` should eventually link to a study,
memo or evaluation stored here.

## Workstreams

See `PLAN.md` §6 for R1–R7. Each study gets a folder:

```
research/
  R1-legal/
  R2-users/
  R3-evidence/
  R4-safety/
  R5-human-factors/
  R6-impact/
  R7-comparative/
```

## Study template

```markdown
# R# — title
Question:
Scope:
Method:
Participants / corpus:
Ethics & consent:
Findings:
Implications for CHA / ORA / control plane:
Open questions:
Artefacts (interviews, memo, dataset, code):
Council decision requested:
```

## Dataset catalog template

| Dataset | Source | Fields | PII status | Lawful basis | Retention | Owner | Approved use |
|---|---|---|---|---|---|---|---|
| Benchmark cases | `scripts/seed.py` | case, ledger, complaint | synthetic | demo | n/a | ACC | dev/eval only |
| Synthetic receipts | OCR demo docs | text, confidence | synthetic | demo | n/a | research | OCR eval |
| De-identified real files | TBD | TBD | masked + reviewed | DPO approval | TBD | ACC | pilot only |

## Ethics rules

- No real complainant data in research without DPO approval and purpose limitation.
- No model training on case data unless separately approved by council.
- Interview consent must explain recording, storage and withdrawal.
- Publish only aggregated findings; never complainant narratives or advocate defence material.
