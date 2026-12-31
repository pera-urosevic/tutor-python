# Add profiles page to the frontend [DONE]

## Description

Add a `Profiles` button to the landing page and a profiles view where the user can list, add, edit, activate and delete profiles. The API key is write-only and masked; leaving it empty while editing keeps the stored key. Deleting asks for confirmation.

## Files

- `frontend/src/api.ts`
- `frontend/src/api.test.ts`
- `frontend/src/components/Profiles.tsx`
- `frontend/src/components/Profiles.module.css`
- `frontend/src/components/Profiles.test.tsx`
- `frontend/src/components/LandingPage.tsx`
- `frontend/src/components/LandingPage.test.tsx`
- `frontend/src/App.tsx`
- `frontend/src/App.test.tsx`

## Checklist

- [x] Add typed API client calls and response validators for list, create, update, delete and activate (check: `api.test.ts` covers the redacted key and error responses)
- [x] Build the Profiles page with a profile list, active badge, add/edit form and delete confirmation (check: component tests exercise add, edit, activate and delete)
- [x] Mask the API key input and send an empty value on edit to keep the current key (check: a test asserts the update request carries no key when the field is untouched)
- [x] Add the `profiles` view and the landing-page button (check: `App.test.tsx` opens the page from the landing page)
- [x] Run the frontend checks (check: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint` exits 0)

## Verification

- Command: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint`
- Expect: `exit 0`
- Manual: `none`

## Notes

- There is no router library; follow the existing `view` state pattern in `App.tsx` and the CSS-module conventions.
- Reuse `HttpError` and the existing request/validator patterns in `api.ts`.
- Keep the form accessible: labels for every field, an `aria-live` error area, and a focusable confirmation for delete.
- Display all profile fields except the key; the key field shows only whether a key is set.
- Only the user may add `# type: ignore` or similar comments.
- Applied: `frontend/src/api.ts` adds `ProfileResponse` (with `has_key`, no `ai_key`), the writable `ProfileRequest`, validators for a profile and a profile list, and `fetchProfiles`/`createProfile`/`updateProfile`/`deleteProfile`/`activateProfile` over the existing `request` + `withEndpointMessage` pattern. `api.test.ts` covers the redacted key (`has_key` only), a malformed payload, endpoint error messages, and the method/URL/body of every call.
- Applied: `frontend/src/components/Profiles.tsx` + `Profiles.module.css` render the profile list (name, active badge, every field except the key, and whether a key is set), an add/edit form with a labelled control for every field, an `aria-live` error area, and an inline delete confirmation that focuses its confirm button. The key input is `type="password"` and, when editing, shows a keep-current hint; `requestFromForm` omits `ai_key` when it is empty, so an untouched field sends no key and the backend keeps the stored one. `Profiles.test.tsx` (9 tests) covers listing, add, edit without a key, edit with a new key, activate, delete cancel/confirm, load error, and save error.
- Applied: `LandingPage.tsx` gains an `onOpenProfiles` prop and a Profiles link; `App.tsx` adds the `profiles` view. `LandingPage.test.tsx` and `App.test.tsx` (a new test opens the page from the landing page and fetches `/api/profiles`) cover the wiring.
- Checks: `pnpm -C frontend run test` → 112 passed; `pnpm -C frontend run typecheck` → clean; `pnpm -C frontend run lint` → clean; the combined Verification command → exit 0.
- `PLAN.md` was left untouched; documentation is task 104.
