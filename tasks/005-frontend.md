# M5: Frontend [DONE]

## Description

Complete and verify the M5 frontend vertical slice: landing, Stories header/upload/picker, empty-state New story prompt, explicit generation only, polling, reader, inspector, translation, Words, Profiles, theme/direction, and updated component tests for the new API shapes.

## Files

- `frontend/src/api.ts`
- `frontend/src/App.tsx`
- `frontend/src/hooks/**`
- `frontend/src/components/**`
- `frontend/src/test/fixtures.ts`
- `frontend/src/**/*.test.tsx`
- `frontend/src/**/*.test.ts`

## Checklist

- [x] Update API types, validation, and error handling to use HTTP `detail` and new response shapes
- [x] Remove automatic story generation on idle and keep upload errors local to the view
- [x] Update profile forms/tests for full `ProfileRequest` payloads and empty-key preservation
- [x] Update words and translation component tests for non-null glosses and new feedback shapes
- [x] Verify landing, theme/direction, reader, inspector, polling, and ErrorBoundary tests
- [x] Run frontend tests, typecheck, and lint until all pass

## Verification

- Command: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint`
- Expect: `exit 0`
- Manual: `none`

## Notes

Preserve React Compiler compatibility, strict TypeScript, CSS Modules, and jsx-a11y rules. Do not add type suppressions. Story generation starts only after pressing New story.

- Item 1: Strengthened `api.ts` runtime validation for story/sentence/select/translation/words shapes (non-null words gloss, detailed feedback corrections), made `ApiError` retain server `detail` and fall back to status text only when detail is absent; updated `api.test.ts` with detail/fallback/malformed payload coverage and full `ProfileRequest` payloads; `pnpm -C frontend exec vitest run src/api.test.ts` → 32 passed.
- Item 2: Confirmed `App.tsx` and `useStoryState.ts` never auto-generate on idle and keep upload errors in local `StoriesView` state; replaced idle auto-generation tests with explicit idle empty-state and New story-only generation tests, and rewrote upload-error tests to trigger local upload rejections with HTTP detail; updated `test/fixtures.ts` to new response shapes.
- Item 3: Updated `Profiles.test.tsx` to assert full `ProfileRequest` payloads on create/edit, omitted `ai_key` on untouched edit, retained key input submission, and HTTP detail/fallback error display.
- Item 4: Updated `Inspector.test.tsx`, `StoryBody.test.tsx`, `Words.test.tsx`, and `TranslationPractice.test.tsx` for `gloss: null` handling, non-null Words glosses, null lookup links, and rejected translation checks with `ApiError` detail.
- Item 5: Ran existing landing/theme/reader/inspector/polling/ErrorBoundary tests; all passed (13 files, 138 tests).
- Item 6: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint` → exit 0 (138 tests passed).
