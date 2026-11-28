# Accessibility statement

## Scope

This statement covers the ACC case workbench web interface in `web/`, the local
FastAPI documentation and the advisory tooling that supports them. It does not
cover external eCitizen, LSK, OAG or Judiciary services, which are mocked here.

Target standard: **WCAG 2.2 AA**, using GOV.UK Design System patterns where
possible. The exact standard, legal wording and conformance date are **TO CONFIRM**
with the Super Council.

## Built-in support

- A skip link moves keyboard focus to the main landmark.
- Visible `:focus-visible` outlines and 44px minimum targets are applied to
  controls.
- Form controls have programmatic labels; status messages use `aria-live` or
  `role="status"`.
- The mock sync drawer is a labelled dialog with keyboard focus handling.
- Reduced-motion preferences are respected.
- Plain-language task names and case identifiers are used instead of colour
  alone.

## Accessibility Review Agent (ARA)

ARA is an advisory assistance agent in Plane C. It consumes `axe-core` results
from `npm --prefix web run test:a11y`, cites rule IDs and file/line locations,
and writes findings as drafts through `POST /control-plane/accessibility/report`.
It never changes case state, issues orders, emits system-of-record outbox
events or holds a statutory role. Its charter is in
`agents/accessibility-review-agent.md`; the agent identifier and version are
**TO CONFIRM**.

## Testing

```powershell
npm --prefix web install
npm --prefix web run test:a11y
npm --prefix web run build
python -m pytest -q
```

The `test:a11y` script runs `jest-axe` against the workbench, complaint filing,
grounds guidance and good-standing views. It also checks the skip link, form
labels and drawer focus behaviour. Manual checks are still required for screen
reader announcements, zoom/reflow and colour contrast.

## Known limitations

- Automated DOM checks cannot fully judge colour contrast or reading order in a
  real browser; manual review is required before a formal conformance claim.
- The sync drawer is a local mock; no live agency service is tested here.
- Low-confidence OCR is held for human review and is not presented as an
  accessibility finding.
- Official ACC contact details, statutory names and review dates are **TO CONFIRM**.

## Contact

Report accessibility problems to the ACC registry — **TO CONFIRM** email,
telephone and response time.
