# Extract StoryBody component [DONE]

## Description

Replace the five-way nested ternary in the `App.tsx` story region with a
`StoryBody` component that uses early returns or a small `switch`. While
extracting it, render a friendly empty state instead of the raw machine state and
stop allocating a fresh empty sentence array on every render.

## Files

- `frontend/src/App.tsx`
- `frontend/src/components/StoryBody.tsx` (new)
- `frontend/src/components/StoryBody.test.tsx` (new)
- `frontend/src/App.test.tsx`

## Checklist

- [x] Create `StoryBody` taking the story-region props and render the upload-error, generating, error, story, and fallback branches with early returns or a `switch` (check: `App.tsx` has no nested ternary for the story region)
- [x] Replace the raw `{storyState.state}` fallback with a friendly empty state (check: a test asserts the literal text `ready` is never shown when `story` is null)
- [x] Define a module-level `EMPTY_SENTENCES: SentenceResponse[] = []` and use it instead of `?? []` (check: the `words` memo no longer invalidates on every render with no story)
- [x] Keep the existing DOM structure and class names for every branch (check: the existing `App` tests pass unchanged)
- [x] Add `StoryBody.test.tsx` covering each branch directly (check: the new test file passes)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- This is a behavior-preserving render refactor except for the fallback text.
- Keep the `role="alert"` attributes, class names, and ordering of the upload
  error inside the story branch.
- Do not move data fetching into `StoryBody`; it stays presentational.
- Extracted the story region into `StoryBody` with early returns plus a `switch`
  on `storyState.state`; `App.tsx` keeps the `<div id="story">` wrapper and the
  word-selection/navigation wiring. The fallback now renders
  "No story to show yet. Upload a story or create a new one." instead of the raw
  state. Added module-level `EMPTY_SENTENCES` so the `words` memo keeps a stable
  dependency when there is no story. Added `StoryBody.test.tsx` covering all
  branches. Ran `pnpm -C frontend run typecheck && pnpm -C frontend run test` →
  exit 0 (48 tests). Note: `TranslationPractice > clears feedback and re-enables
  Check when the selected story changes` is intermittently flaky on `main`
  (reproduced before these changes); a rerun passes.
