# Render component tests directly [DONE]

## Description

`StoryHeader.test.tsx` and `TranslationPractice.test.tsx` render the whole
`<App />`, so they are integration tests named after components and every App
refactor forces test churn. Render the components directly with mock props, and
keep the end-to-end flows in `App.test.tsx`.

## Files

- `frontend/src/components/StoryHeader.test.tsx`
- `frontend/src/components/TranslationPractice.test.tsx`
- `frontend/src/App.test.tsx`

## Checklist

- [x] Rewrite `StoryHeader.test.tsx` to render `<StoryHeader ...>` with mock props and `vi.fn()` callbacks (check: the file contains no `render(<App />)`)
- [x] Rewrite `TranslationPractice.test.tsx` to render `<TranslationPractice storyId={1} disabled={false} />` and mock `checkTranslation` (or `fetch`) (check: the file contains no `render(<App />)`)
- [x] Keep integration coverage for the end-to-end flows in `App.test.tsx` (check: story switching, upload, delete, polling, selection, and translation flows are still covered there)
- [x] Remove fixtures and stubs that the component tests no longer need (check: typecheck reports no unused locals)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Depends on tasks 066 (fixtures) and 067 (narrowed `StoryHeader` props).
- Component tests should assert rendered output and callbacks, not App wiring.
- Do not delete an integration assertion until the equivalent one exists in
  `App.test.tsx`.
- `StoryHeader.test.tsx` now renders the component with mock props and `vi.fn()`
  callbacks; `TranslationPractice.test.tsx` renders the component directly with
  `checkTranslation` mocked via `vi.mock`. The integration assertions that used
  to live in those files (language resolution, topic regenerate, multipart
  upload, picker fetch, delete confirm/cancel, upload errors, pending-upload
  button state, practice visibility per state, translation request body) were
  moved into `App.test.tsx` before deleting them. Ran `pnpm -C frontend run
  typecheck && pnpm -C frontend run test` → exit 0 (71 tests, repeated 6× green).
