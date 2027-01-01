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

## Applicant access needs

The citizen filing experience is not complete yet. The current complaint form
route is a placeholder; accessibility preferences alone do not make the filing
journey accessible. When implementing it:

- Prioritise blind and low-vision applicants first: use semantic headings and
  form groups, announced step/progress changes, predictable keyboard focus,
  descriptive link and upload names, and field-specific errors that are
  announced and linked to their controls. Never make visual-only instructions,
  CAPTCHA, drag-and-drop, or colour the sole way to complete a step.
- Ask for English or Kiswahili preference at the start. Keep that language
  consistent across questions, help text, errors, review, and confirmation.
  Kiswahili wording must be plain-language and reviewed by fluent speakers and
  ACC before being treated as an official translation.
- Offer a guided, one-question-at-a-time option as well as a reviewable full
  form. Do not require speech, video, a mouse, a timed response, or a specific
  literacy level.
- Support keyboard-only use, screen readers, zoom/reflow, high contrast, clear
  focus, large touch targets, and plain-language English/Kiswahili content.
  Provide captions/transcripts for any future audio or video instructions.
- Give clear progress, field-level errors and a linked error summary. Preserve
  entered data after validation errors, and allow a person to request help from
  an authorized supporter or Registry officer without asking them to disclose
  a diagnosis.
- Do not store complaint drafts or accessibility-related personal details in
  browser storage by default. Any save-and-resume feature needs an approved
  secure design and retention period.
- Test with disabled applicants and assistive-technology users, alongside
  automated checks. Include cognitive, visual, hearing, motor, and low-literacy
  access needs without assuming one setting works for everyone.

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

- The applicant-facing complaint route is currently a placeholder. The
  accessibility panel's plain-language and read-aloud controls are not yet
  validated as effective across page content; do not treat them as completed
  accommodations.
- Kiswahili accessibility labels and filing guidance need review by fluent
  speakers and disabled applicants before claiming a complete localized
  experience.
- Automated DOM checks cannot fully judge colour contrast or reading order in a
  real browser; manual review is required before a formal conformance claim.
- The sync drawer is a local mock; no live agency service is tested here.
- Low-confidence OCR is held for human review and is not presented as an
  accessibility finding.
- Official ACC contact details, statutory names and review dates are **TO CONFIRM**.

## Contact

Report accessibility problems to the ACC registry — **TO CONFIRM** email,
telephone and response time.
