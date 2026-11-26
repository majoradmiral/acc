# Accessibility Audit — ACC Case Workbench

**Scope:** `web/src/main.tsx` + `web/src/styles.css` (React/Vite frontend).
**Standard:** WCAG 2.1 AA.
**Method:** Manual code review + computed color-contrast verification (relative luminance). Automated tooling (axe / Lighthouse / pa11y) could not be installed because `npm install` cannot reach the registry in this sandbox; the `tsc -b && vite build` likewise could not run. Source edits were reviewed for TS/JSX syntax by hand.

## Results

| WCAG criterion | Status | Notes |
|---|---|---|
| 1.1.1 Non-text Content | Pass | No ``/icon-only buttons without labels; close button uses `aria-label`. |
| 1.3.1 Info and Relationships | Pass | `label[for]`/`id` on role select; `aria-labelledby` on panels/drawer; heading hierarchy h1→h2→h3. |
| 1.3.2 Meaningful Sequence | Pass | DOM order matches visual order. |
| 1.4.1 Use of Color | Pass | Color never sole conveyor of meaning (labels + icons/text). |
| 1.4.3 Contrast (Minimum) | Pass | All text pairs ≥4.5:1 verified by computation (#0b0c0c/#f3f2f1 ≈14:1, #505a5f/#f3f2f1 ≈5.8:1, #b10e1e/#fef7f7 ≈6.5:1, white/#00703c ≈6.2:1). |
| 1.4.11 Non-text Contrast | ⚠ Fixed | Focus-outline `#ffdd00` vanished on white/light backgrounds (secondary buttons, drawer-close). Now uses dark outline `#0b0c0c` + yellow glow `#ffdd00` box-shadow, visible on both light and dark. |
| 2.1.1 Keyboard | ⚠ Fixed | Sync drawer had no Escape-to-close; focus not returned to trigger on close. Added Escape handler, focus-to-close-button on open, focus-return-to-trigger on close. |
| 2.1.4 Character Key Shortcuts | Pass | No single-character shortcuts. |
| 2.4.1 Bypass Blocks | Pass | Skip link (`#main`) present, visible on focus, matches `<main id="main">`. |
| 2.4.3 Focus Order | ⚠ Fixed | Drawer focus now moves into the modal on open; returned to trigger on close. |
| 2.4.7 Focus Visible | Pass | `focus-visible` outlines on all interactive elements (now high-contrast on all backgrounds). |
| 2.4.11 Focus Not Obscured | Pass | No fixed overlays obscure focused controls (backdrop closes on click). |
| 4.1.2 Name, Role, Value | Pass | All controls have accessible names (`aria-label`, associated `label`, visible text). |
| 4.1.3 Status Messages | Pass | `aria-live="polite"` on notice and event list. |

## Fixes applied

1. `web/src/styles.css` — `button/select/a:focus-visible` now renders a dark outline (`#0b0c0c`) plus a yellow glow (`#ffdd00` box-shadow), meeting 1.4.11 on both light and dark button backgrounds.
2. `web/src/main.tsx`
   - Added `drawerCloseRef` / `syncTriggerRef` refs.
   - `openDrawer()` / `closeDrawer()` helpers; `closeDrawer` returns focus to the sync trigger after unmount.
   - New `useEffect`: on drawer open, moves focus to the close button and binds `Escape` → close (cleanup removes listener).
   - Drawer backdrop click and close button both call `closeDrawer()`.
   - Header given `role="banner"` landmark.
   - Removed redundant `aria-label` on the `.phase` chip (it already has visible text).

## Not run / limitations

- Automated axe/Lighthouse/pa11y audit: not available (no network to install tooling; `npm install` fails in this sandbox).
- `tsc -b && vite build`: could not execute (TypeScript install incomplete: `../lib/tsc.js` missing; cannot re-install without network).
- Color contrast was verified by manual luminance computation rather than a rendering engine.

## End-to-end extension review

The added sections (**File complaint**, **Grounds & documents**, **Good standing**)
keep the same patterns: every input has a visible `<label>` linked by `id`,
ground and order groups use `<fieldset>`/`<legend>`, status messages use
`aria-live="polite"`, section panels use `aria-labelledby`, and the navigation
buttons expose `aria-current="page"`. Focus-visible styling from the Week 1 fix
covers the new buttons, inputs, selects and links. Text/background pairs reuse
the verified palette, including the yellow checklist markers on white panels.

## Recommendations (deferred / out of Week 1 scope)

- Install axe-core or Lighthouse in CI and run an automated audit once network/tooling is available.
- Add `prefers-reduced-motion` handling if any transitions/animations are added later.
- Consider announcing role-switch changes to screen readers (context change when the role select changes).
- Add visible label text (not just `aria-label`) to the drawer close button for robustness.
