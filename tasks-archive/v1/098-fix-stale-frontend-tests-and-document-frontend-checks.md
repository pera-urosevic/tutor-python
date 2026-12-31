# Fix stale frontend tests and document frontend checks [DONE]

## Description

The landing-page tagline moved from `StoryHeader` to `LandingPage` and the "Tutor" heading was removed, leaving two Vitest tests asserting UI that no longer exists. Update the stale tests to match the current components, and record the frontend quality gates in `AGENTS.md` so frontend testing is part of the required checks.

## Files

- `frontend/src/components/StoryHeader.test.tsx`
- `frontend/src/components/LandingPage.test.tsx`
- `frontend/src/App.test.tsx`
- `AGENTS.md`

## Checklist

- [x] Update `StoryHeader.test.tsx`: remove the stale `.tagline` assertion and rename the test to what it now checks (languages, no picker, no Remove button)
- [x] Add the tagline text assertion to `LandingPage.test.tsx` and rename its first test to include the tagline
- [x] Replace the `heading "Tutor"` assertion in `App.test.tsx` with the landing-page tagline text
- [x] Add a Frontend subsection to the `AGENTS.md` Required checks listing `pnpm -C frontend run test`, `typecheck`, and `lint`

## Verification

- Command: `pnpm -C frontend run test`
- Expect: `exit 0` and output contains `Tests  93 passed`
- Manual: open `AGENTS.md` and confirm the Required checks section lists the three frontend commands

## Notes

- The React component code is correct; change only the test files and `AGENTS.md`. Do not edit `StoryHeader.tsx`, `LandingPage.tsx`, or `App.tsx`.
- The tagline now renders in `LandingPage.tsx` as "Learn a language, one word at a time."; the landing page has no "Tutor" heading.
- Keep frontend files tab-indented with double quotes, matching the existing style.

- Applied: stale tagline assertion removed from `StoryHeader.test.tsx`, tagline assertion added to `LandingPage.test.tsx`, `heading "Tutor"` assertion replaced in `App.test.tsx`, and the Frontend required checks documented in `AGENTS.md`; `pnpm -C frontend run test` → 93 passed (11 files).