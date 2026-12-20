# Add home FAB button [DONE]

## Description

Add a floating action button that returns the user to the landing page. It shows the 🏡 emoji, is styled as a FAB fixed to a corner of the viewport, and is visible in every view except the landing page itself. Clicking it resets the app view to `"landing"` (no full page reload).

## Files

- `frontend/src/components/HomeFab.tsx` (new)
- `frontend/src/components/HomeFab.module.css` (new)
- `frontend/src/components/HomeFab.test.tsx` (new)
- `frontend/src/App.tsx`
- `frontend/src/App.test.tsx`

## Checklist

- [x] Create `HomeFab` in `frontend/src/components/HomeFab.tsx` as a `<button type="button">` with `aria-label="Home"`, the 🏡 emoji as its visible content, and an `onClick` prop.
- [x] Style it in `HomeFab.module.css` as a FAB: `position: fixed`, pinned to a corner (bottom-right unless a reason to differ), circular or pill-shaped with padding, using the existing theme variables (`--panel`, `--border`, `--accent`, …), plus hover and `:focus-visible` states.
- [x] Render `HomeFab` at the `App` level in `frontend/src/App.tsx` for the `stories`, `words`, and `profiles` views only, passing a handler that sets the view back to `"landing"`; it must not appear on the landing page.
- [x] Add `HomeFab.test.tsx` covering that the button renders with the 🏡 emoji and accessible name, and that clicking it calls the handler.
- [x] Extend `App.test.tsx` to assert the FAB is absent on the landing page, present after opening each non-landing view, and that clicking it returns to the landing page.
- [x] Run the frontend checks and fix any failures.

## Verification

- Command: `pnpm -C frontend run test -- src/components/HomeFab.test.tsx src/App.test.tsx`
- Expect: `exit 0`
- Manual: none

## Notes

- Do not introduce URL routing; the app switches views with React state in `App.tsx`.
- Do not call `window.location.reload()`.
- Keep the existing landing-page links and view components unchanged.
- Follow the project style: tabs, double quotes, CSS modules with kebab-case class names.
- If the pinned corner or FAB shape matters to the user, ask rather than guessing beyond the default above.

- Added `frontend/src/components/HomeFab.tsx` with the button, aria-label and `onClick` prop. Ran `pnpm -C frontend run typecheck` → exit 0.
- Added `frontend/src/components/HomeFab.module.css` with fixed bottom-right circular FAB styles, hover and focus-visible states, and wired `className={styles.fab}` into `HomeFab.tsx`. Ran `pnpm -C frontend run typecheck` → exit 0.
- Rendered `HomeFab` in `App.tsx` for the stories, words and profiles views, returning to `"landing"` on click. Ran `pnpm -C frontend run typecheck` → exit 0.
- Added `HomeFab.test.tsx` covering the emoji, accessible name and click handler. Ran `pnpm -C frontend run test -- src/components/HomeFab.test.tsx` → 114 tests passed.
- Extended `App.test.tsx` to check the FAB is hidden on landing, shown in stories, words and profiles, and returns home when clicked. Ran `pnpm -C frontend run test -- src/App.test.tsx` → 115 tests passed.
- Ran `pnpm -C frontend run test` → 115 tests passed, `pnpm -C frontend run typecheck` → exit 0, `pnpm -C frontend run lint` → exit 0. No fixes needed.
