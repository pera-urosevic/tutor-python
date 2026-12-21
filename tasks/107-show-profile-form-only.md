# Show only the profile form while it is open [DONE]

## Description

On the Profiles page, the form currently renders below the whole profiles list. Hide the list and the Add profile button whenever the form is open (both Add and Edit), so the form is the only content shown. Keep the existing "Add profile" / "Edit profile" heading and the Cancel button; Save or Cancel returns to the list.

## Files

- `frontend/src/components/Profiles.tsx`
- `frontend/src/components/Profiles.test.tsx`

## Checklist

- [x] Render the profiles list and Add profile button only when `form` is `null` in `Profiles.tsx`
- [x] Keep the form (heading, fields, Save, Cancel) visible when `form` is set, for both Add and Edit
- [x] Add a test asserting the list is hidden while editing and reappears after Cancel
- [x] Add a test asserting the list is hidden while adding and reappears after Cancel

## Verification

- Command: `pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: none

## Notes

Do not change the form fields, the save/delete/activate behavior, or the CSS other than what the layout change requires. Do not touch the backend.

- Guarded the list block with `form !== null ? null : ...` in `Profiles.tsx`; the form keeps its heading and Cancel button.
- Added two tests to `Profiles.test.tsx` (edit → Cancel, add → Cancel) asserting the list is hidden while the form is open.
- `pnpm -C frontend run test` → 117 tests passed, exit 0.
- Also ran `pnpm -C frontend run typecheck` and `pnpm -C frontend run lint` → exit 0.
- Updated `PLAN.md` section 4 to note the form replaces the list while open.
