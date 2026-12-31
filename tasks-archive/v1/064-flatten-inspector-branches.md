# Flatten Inspector branches [DONE]

## Description

`Inspector.tsx` nests four-way ternaries, and the error and gloss branches repeat
the same lookup-link and sentence-link markup. Extract small presentational pieces
so the component reads as a flat set of named branches.

## Files

- `frontend/src/components/Inspector.tsx`
- `frontend/src/components/Inspector.test.tsx` (new)

## Checklist

- [x] Add a `LookupLink` component that renders an anchor with `target="_blank"` and `rel="noopener noreferrer"` when the href is non-null, and plain text otherwise (check: a test covers both cases)
- [x] Add a `SentenceLine` component that uses `LookupLink` for the sentence text (check: the error and gloss branches share it)
- [x] Flatten the error/gloss branches into named subcomponents or early returns (check: `Inspector` has no nested `<>` ternary for error and gloss)
- [x] Preserve the existing class names, `dir` attributes, and `role="alert"` (check: the existing `App` inspector tests pass unchanged)
- [x] Add `Inspector.test.tsx` covering idle, error, gloss, and missing-gloss results (check: the new test file passes)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Keep the loading class behavior (`inspector loading`) and the previous content
  staying visible during a lookup.
- Do not move lookup logic into `Inspector`; it stays presentational.
- Split `Inspector` into `LookupLink` (anchor with `target`/`rel` when the href
  exists, plain text otherwise), `SentenceLine` (shared by the error and gloss
  branches), and an `InspectorContent` with flat early returns for the idle,
  error, gloss, and missing-gloss cases. Class names, `dir`, `role="alert"`, and
  the loading class are unchanged. Added `Inspector.test.tsx` for all four
  branches plus link and no-link rendering. Ran `pnpm -C frontend run typecheck
  && pnpm -C frontend run test` → exit 0 (54 tests).
