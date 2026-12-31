# Harden API transport layer [DONE]

## Description

Every function in `api.ts` repeats fetch, an `ok` check, an endpoint-specific
error message, and an unchecked `as T` cast. Add one generic `request<T>` helper
and validate the response shapes at runtime so a malformed payload fails loudly
instead of producing silently `undefined` fields.

## Files

- `frontend/src/api.ts`
- `frontend/src/api.test.ts` (new)

## Checklist

- [x] Add `async function request<T>(url: string, init?: RequestInit): Promise<T>` that performs the fetch, throws on non-OK responses, and parses JSON (check: every endpoint function calls it)
- [x] Preserve each endpoint's existing user-facing error message (check: a test asserts a 500 still rejects with the same message as before)
- [x] Add small hand-written runtime guards for `StoryStateResponse`, `SelectResponse`, and `TranslationCheckResponse` that throw on a malformed payload instead of returning bad data (check: a test feeds `{}` and expects a rejection)
- [x] Keep the request/response interfaces and function signatures unchanged (check: typecheck passes and no call site changes)
- [x] Add `api.test.ts` covering success, non-OK status, and malformed shape (check: the new test file passes)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `api.ts` must stay React-free: no hooks or component imports.
- No schema library is installed; keep the guards small and hand-written unless a
  dependency is already present. Do not disable TypeScript with `any` or
  `@ts-ignore`.
- Validation only needs to catch missing or wrong-typed top-level fields; it does
  not need to validate every nested token.
- Added `request<T>` (fetch, `HttpError` on non-OK, JSON parse) plus hand-written
  top-level guards for `StoryStateResponse`, `SelectResponse`, and
  `TranslationCheckResponse`. Each endpoint keeps its original message via a
  shared `withEndpointMessage` catch, so a 500 still rejects as
  "Failed to load story: 500" while a malformed payload rejects as
  "Malformed ... payload". The `selectWord`/`checkTranslation` parameters were
  renamed from `request` to `payload` to avoid shadowing the helper (call sites
  are positional and unchanged). Added `api.test.ts` for success, non-OK
  messages, and malformed/wrong-typed payloads. Ran `pnpm -C frontend run
  typecheck && pnpm -C frontend run test` → exit 0 (61 tests).
