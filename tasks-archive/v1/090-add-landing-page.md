# Add landing page [DONE]

## Description

Add a landing page that renders first and shows a menu with a single "Stories" link. Clicking "Stories" reveals the existing story reader UI (header, story body, inspector, and translation practice) with all current behavior unchanged. The menu is structured so future items can be added later.

## Files

- `frontend/src/App.tsx`
- `frontend/src/components/LandingPage.tsx`
- `frontend/src/components/LandingPage.test.tsx`
- `frontend/src/App.test.tsx`

## Checklist

- [x] Add a `LandingPage` component with a `<nav>` menu containing a single "Stories" link that invokes an `onOpenStories` callback (check: `LandingPage.test.tsx` renders the menu and firing click on "Stories" calls the callback once)
- [x] Update `App` to start on the landing page and render the existing story UI only after "Stories" is clicked, without mounting the story state hook or fetching `/api/story` before then (check: `App.test.tsx` confirms the landing menu is shown and `fetch` is not called until "Stories" is clicked)
- [x] Keep the existing story UI and all current behaviors intact after navigating to Stories (check: update existing `App.test.tsx` flow tests to enter Stories first, then run the full frontend test suite)
- [x] Run the frontend and repository checks (check: `npm --prefix frontend test`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run lint`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .` all exit 0)

## Verification

- Command: `npm --prefix frontend test && npm --prefix frontend run typecheck && npm --prefix frontend run lint && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open the app, confirm the landing page shows a menu with only "Stories", and confirm clicking it shows the existing story reader UI.

## Notes

- Only change frontend code; do not modify backend routes, `/api` endpoints, or story behavior.
- Do not add a routing dependency or change URLs; switch views with local React state so future menu items can be added to `LandingPage` and wired in `App`.
- Do not fetch story state while the landing page is visible; mount the existing story view (and its hooks/polling) when "Stories" is opened.
- Follow the existing frontend style (tabs, double quotes) and keep component tests alongside their components.
- Applied: added `LandingPage` with a `Main` nav containing only the `Stories` link; `App` starts on the landing page via local state and mounts the existing reader as `StoriesView` only after the link is clicked. Updated `App.test.tsx` with a `renderStories()` helper plus a test proving the landing view does not fetch `/api/story`; added `LandingPage.test.tsx`.
- Checks: `npm --prefix frontend test` → 80 passed (9 files); `npm --prefix frontend run typecheck` → exit 0; `npm --prefix frontend run lint` → exit 0; `uv run ruff check .` → passed; `uv run ruff format --check .` → 124 files formatted; `uv run pyright .` → 0 errors, 0 warnings.
- Pending: manual browser confirmation of the landing menu and Stories navigation before marking DONE.
- Follow-up: updated `README.md` Interaction section with the landing page menu and Words mode.
- DONE: manual browser check confirmed by the user; marked complete.
