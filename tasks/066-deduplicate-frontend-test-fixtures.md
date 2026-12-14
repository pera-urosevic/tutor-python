# Deduplicate frontend test fixtures [DONE]

## Description

`readyState`, `generatingState`, the deferred/ok-response helpers, and several
other fixtures are copy-pasted across `App.test.tsx`, `StoryHeader.test.tsx`, and
`TranslationPractice.test.tsx`. Move the shared data and generic helpers into one
test module so the copies cannot drift.

## Files

- `frontend/src/test/fixtures.ts` (new)
- `frontend/src/App.test.tsx`
- `frontend/src/components/StoryHeader.test.tsx`
- `frontend/src/components/TranslationPractice.test.tsx`

## Checklist

- [x] Move `readyState`, `secondState`, `generatingState`, `errorState`, `selectResponse`, `feedbackResponse`, and `correctionResponse` into `test/fixtures.ts` (check: each is declared once and no duplicate constant remains)
- [x] Move the generic helpers and types (`deferred`, `okResponse`, `FetchResponse`, `Deferred`) into the same module (check: the three test files import them)
- [x] Keep endpoint-specific stubs (`stubFetch`, `stubStoryFetch`, `tokenText`, `glossForRequest`) local to the tests that need them (check: no test loses behavior)
- [x] Run the frontend tests (check: all existing tests pass with unchanged assertions)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- This task is mechanical: do not rewrite assertions or change test behavior.
- Do not move `flushAsync`; the next task replaces it.
- Keep the fixtures typed as `StoryStateResponse` and friends from `api.ts`.
- Added `frontend/src/test/fixtures.ts` with the shared story states,
  `selectResponse`, translation responses, `FetchResponse`/`Deferred` types, and
  the `deferred`/`okResponse` helpers. `App.test.tsx`, `StoryHeader.test.tsx`,
  and `TranslationPractice.test.tsx` import them; the canonical `readyState` uses
  the two-story version the header and translation tests already relied on (the
  App tests did not assert the story count). Endpoint-specific stubs
  (`stubFetch`, `stubStoryFetch`, `tokenText`, `glossForRequest`, `FetchHandler`)
  and `flushAsync` stay local. Ran `pnpm -C frontend run typecheck && pnpm -C
  frontend run test` → exit 0 (61 tests). Note: `StoryBody.test.tsx` and
  `Inspector.test.tsx` keep their own tailored fixtures; they are outside this
  task's file list and their values differ deliberately.
