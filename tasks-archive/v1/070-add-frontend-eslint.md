# Add frontend ESLint [DONE]

## Description

The frontend has no linter, so missing hook dependencies, stale closures, and JSX
accessibility problems go unnoticed. Add ESLint with the TypeScript,
`react-hooks`, and `jsx-a11y` rule sets and make the codebase lint clean.

## Files

- `frontend/package.json`
- `frontend/eslint.config.js` (new)
- `frontend/pnpm-lock.yaml`

## Checklist

- [x] Add ESLint with the TypeScript, `react-hooks`, and `jsx-a11y` plugins and a `lint` script (check: `pnpm -C frontend run lint` executes)
- [x] Configure `react-hooks/exhaustive-deps` and the recommended `jsx-a11y` rules for `src/**/*.{ts,tsx}` (check: the config enables both plugins)
- [x] Fix or explicitly justify every reported violation (check: lint exits 0 with no warnings)
- [x] Run lint, typecheck, and tests (check: all three exit 0)

## Verification

- Command: `pnpm -C frontend install && pnpm -C frontend run lint && pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Use flat config to match the installed ESLint version; keep the project's tab
  indentation and double quotes.
- Use `pnpm` so `pnpm-lock.yaml` stays authoritative; run
  `pnpm -C frontend install` after adding the dependencies.
- If a new dependency cannot be installed, stop and report it instead of
  disabling the rules.
- Do not add stylistic rules that fight the existing formatting.
- Added ESLint 9 (flat config) with `@eslint/js`, `typescript-eslint`,
  `eslint-plugin-react-hooks`, `eslint-plugin-jsx-a11y`, and `globals`; the
  versions are pinned exactly like the rest of `package.json`, and the `lint`
  script is `eslint src`. ESLint 10 was installed first but `jsx-a11y@6.10.2`
  only supports up to ESLint 9, so the toolchain was pinned to 9.39.5.
- The only violation was `react-hooks/set-state-in-effect` in
  `TranslationPractice`'s story-id reset effect. It was fixed by adjusting the
  state during render (the guarded pattern already used in `useWordSelection`)
  instead of disabling the rule; the tests covering the reset still pass.
- Ran `pnpm -C frontend install && pnpm -C frontend run lint && pnpm -C frontend
  run typecheck && pnpm -C frontend run test` → exit 0 (71 tests).
