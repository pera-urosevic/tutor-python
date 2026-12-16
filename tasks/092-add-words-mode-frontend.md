# Add Words mode frontend [DONE]

## Description

Add the Words learning mode to the frontend and expose it from the landing-page menu. The mode fetches a round from task 091, shows the sentence with an underline in place of the goal word, displays the six shuffled option buttons, gives positive feedback and fills the blank on a correct pick, gives negative feedback and disables a wrong pick, and automatically loads the next round after a short delay. It shows the current round number, keeps playing indefinitely, and offers Retry when a round cannot be loaded.

## Files

- `frontend/src/api.ts`
- `frontend/src/api.test.ts`
- `frontend/src/components/Words.tsx`
- `frontend/src/components/Words.test.tsx`
- `frontend/src/components/Words.css`
- `frontend/src/components/LandingPage.tsx`
- `frontend/src/components/LandingPage.test.tsx`
- `frontend/src/App.tsx`
- `frontend/src/App.test.tsx`

## Checklist

- [x] Add the Words round response types, runtime parser, and `fetchWordsRound()` request to `api.ts` (check: `api.test.ts` covers a valid payload, a malformed payload, and a non-OK response)
- [x] Add `Words` with a loading state, error state with Retry, "Round N" label, sentence tokens with the goal token rendered as an underline, and six option buttons (check: `Words.test.tsx` asserts the blank replaces only the goal token, all six options render, and the round label starts at "Round 1")
- [x] On a correct click, fill the blank with the answer, show positive feedback, disable all options, wait 1000 ms, fetch the next round, and increment the round number; on a wrong click, show negative feedback and disable only that button (check: `Words.test.tsx` uses fake timers to cover both paths, the auto-advance delay, and the incremented label)
- [x] Ignore stale round responses and avoid fetching or updating state after unmount (check: `Words.test.tsx` resolves an older request after a newer one and unmounts during the auto-advance delay)
- [x] Add a "Words" menu item to the landing page and wire it in `App` so Stories keeps its current behavior and Words opens `Words` (check: `LandingPage.test.tsx` and `App.test.tsx` cover both menu items and both views)
- [x] Run the frontend and repository checks (check: `npm --prefix frontend test`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run lint`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .` all exit 0)

## Verification

- Command: `npm --prefix frontend test && npm --prefix frontend run typecheck && npm --prefix frontend run lint && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open the app, choose Words, play several rounds, confirm the round number increases, a correct word fills the underline with positive feedback before the next round, wrong choices are disabled with negative feedback, and Retry appears when the round request fails.

## Notes

- Depends on task 090 for the landing page and task 091 for the round endpoint. Do not start this task until both are applied.
- Use local React state in `App` for the view switch; do not add a routing dependency or change URLs.
- Keep the auto-advance delay at 1000 ms and clear its timer on unmount so no request fires after leaving the view.
- Do not fetch a round until the user opens Words. Do not change the Stories view, story API calls, or backend behavior.
- Style the blank and feedback with the existing theme variables (`--accent`, `--border`, `--muted`, `--panel`) and follow the existing tabs/double-quotes frontend style.
- Keep component tests beside their components and update existing landing/App tests instead of duplicating fixtures.
- Applied: added `WordsRoundResponse`, `fetchWordsRound()`, strict payload parser, and tests in `api.ts`/`api.test.ts`; added `Words` with loading/error/Retry, round label, underlined blank, six options, wrong-button disabling, positive fill/feedback, 1000 ms auto-advance with timer cleanup and sequence-guard stale handling; added `Words.css` using theme variables and `Words.test.tsx` (6 tests, including StrictMode stale-response and unmount cases).
- Applied: landing page now has Stories and Words links, and `App` switches local view state across landing, Stories, and Words without changing URLs or behavior. Updated `LandingPage.test.tsx` (3 tests) and `App.test.tsx` (35 tests).
- Checks: `npm --prefix frontend test` → 91 passed (10 files); `npm --prefix frontend run typecheck` → exit 0; `npm --prefix frontend run lint` → exit 0; `uv run ruff check .` → passed; `uv run ruff format --check .` → 125 files formatted; `uv run pyright .` → 0 errors, 0 warnings. Rebuilt `backend/web/static/react/` with `npm --prefix frontend run build` for manual testing.
- Pending: manual browser confirmation of Words rounds before marking DONE.
- Follow-up: updated `README.md` Interaction section with the landing page menu and Words mode.
- DONE: marked complete on user instruction; automated checks pass (`pnpm -C frontend run test` → 93 passed, typecheck, lint, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .`).
