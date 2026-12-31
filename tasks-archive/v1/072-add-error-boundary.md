# Add an error boundary [DONE]

## Description

A render error anywhere in the React tree currently blanks the page. Wrap the
application in an error boundary that shows a small recovery message instead,
as suggested by the review's linter/robustness note.

## Files

- `frontend/src/components/ErrorBoundary.tsx` (new)
- `frontend/src/components/ErrorBoundary.test.tsx` (new)
- `frontend/src/main.tsx`

## Checklist

- [x] Add a class-based `ErrorBoundary` implementing `getDerivedStateFromError` and rendering a friendly fallback with the error text (check: the component compiles under strict TypeScript)
- [x] Wrap the app in `main.tsx` so every render is covered (check: `main.tsx` renders `<ErrorBoundary><App /></ErrorBoundary>`)
- [x] Add a test that a child throwing during render shows the fallback instead of crashing (check: the test passes and React's expected console error is silenced or asserted)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- React only supports error boundaries as class components; do not try to fake
  one with a hook.
- Keep the fallback minimal and unstyled beyond an existing utility class; do not
  redesign the page.
- Do not catch errors from event handlers or async code; React boundaries do not
  cover those, and the existing per-request error states already handle them.
- Added `ErrorBoundary` with `getDerivedStateFromError` and a
  `componentDidCatch` log, rendering the existing `page`/`story-error` classes
  with a "Something went wrong." message plus the error text. Wrapped `<App />`
  in `main.tsx` (inside `StrictMode`). The test spies on `console.error` to
  silence and assert React's expected error log, and also covers the happy path.
  Ran `pnpm -C frontend run lint && pnpm -C frontend run typecheck && pnpm -C
  frontend run test` → exit 0 (74 tests).
