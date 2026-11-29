# Rework frontend: restore Week 1 workbench flow in active app

## Summary
The backend Week 1/2+ workflows are in good shape and Python tests pass, but the active frontend has been partially migrated to a new router/Tailwind redesign. The redesign is incomplete and has displaced the proven Week 1 workbench demo flow.

## Discrepancies / rework needed

1. **Active UI mismatch**
   - `web/src/main.tsx` now mounts the new router/CitizenLayout app.
   - The old Week 1 workbench is no longer the mounted demo path.

2. **Accessibility test regression**
   - `web/src/accessibility.test.tsx` expects the old workbench (`C-GOLDEN`, role switcher, sync drawer, File complaint/Grounds & documents/Good standing views, "Add another document").
   - `npm --prefix web run test:a11y` currently fails 6/6 due to UI contract mismatch (after adding jsdom `matchMedia` mock).

3. **Week 1 features no longer mounted**
   - Evidence SHA-256/UTC timestamp display, tamper verification UI, and mobile camera-capture file input hints were added to the old workbench.
   - Backend verify endpoint exists: `POST /cases/{case_id}/evidence/{evidence_id}/verify`.
   - These features need to be ported into the active frontend flow.

4. **Incomplete redesign / stubs**
   - Routes/pages added but several are stubs or mock-data: `complaint-new`, `evidence-vault`, `notices`, `profile`, `staff-dashboard`; others use static data.
   - Redesign should either port Week 1 DoD features into the new shell or restore/mount the proven workbench.

5. **Verification gap**
   - `python -m pytest -q`: 121 passed.
   - `npm --prefix web run build`: passes.
   - `npm --prefix web run test:a11y`: 6 failed (UI contract mismatch).
   - Docker clean-run smoke test and 4-minute demo rehearsal/backup recording still need manual verification.

## Suggested fix direction
- Stabilize Week 1 demo path on the active frontend (one UI path).
- Port/restore: case list, C-GOLDEN gap, C-B low-confidence review/verify, C-C redirected, evidence hash/timestamp + tamper verify, guard messaging, sync drawer, role switcher.
- Update a11y tests to the chosen real UI.
- Then resume Week 2/4 cherry-picks (ADR minimal, complainant progress/notice visibility, demo hardening).
