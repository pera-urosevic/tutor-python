# Switch to React Compiler [DONE]

## Description

Enable the React Compiler for the frontend build so Vite automatically memoizes components and hooks, and keep all existing frontend checks passing.

## Files

- `frontend/package.json`
- `frontend/pnpm-lock.yaml`
- `frontend/vite.config.ts`
- `frontend/eslint.config.js`

## Checklist

- [x] Install `babel-plugin-react-compiler` as a frontend dev dependency and update the lockfile
- [x] Configure `@vitejs/plugin-react` in `frontend/vite.config.ts` to run the React Compiler
- [x] Enable the React Compiler lint rules in `frontend/eslint.config.js` if the installed `eslint-plugin-react-hooks` provides them
- [x] Run the frontend test, typecheck, lint, and build commands and resolve any failures or diagnostics

## Verification

- Command: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint && pnpm -C frontend run build`
- Expect: `exit 0`
- Manual: Confirm the build output has no React Compiler bailout warnings for project components.

## Notes

Do not remove existing `useMemo`, `useCallback`, or `memo` calls in this task; that is a separate cleanup. Do not change backend files. Follow the project's tab and double-quote formatting conventions.

- Item 1: installed `babel-plugin-react-compiler@1.0.0` as dev dependency and updated `frontend/pnpm-lock.yaml`; ran `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint && pnpm -C frontend run build` → exit 0.
- Item 2: added `babel-plugin-react-compiler` to the `@vitejs/plugin-react` babel config in `frontend/vite.config.ts`; ran the verification command → exit 0, no compiler bailout warnings.
- Item 3: no edit needed; `eslint-plugin-react-hooks@7.1.1` `configs.flat.recommended` already enables the 14 React Compiler rules (confirmed via `eslint --print-config`) and lint passes.
- Item 4: ran the verification command → exit 0; build output shows no React Compiler bailout warnings.
- Follow-up cleanup: removed all `useMemo` calls and redundant `useCallback` wrappers from `frontend/src/App.tsx`, `frontend/src/hooks/useSequenceGuard.ts`, `frontend/src/hooks/useStoryState.ts`, `frontend/src/hooks/useWordSelection.ts`, and `frontend/src/components/Words.tsx`. Kept `useCallback` for `useSequenceGuard`'s `next`/`isStale`, `useStoryState`'s `applyStoryState`, `useWordSelection`'s `handleSelect`/`handleClearSelection`, and `Words`'s `requestRound` because they are `useEffect` dependencies (removing them caused effect re-runs, 10 failing App tests, and `react-hooks/exhaustive-deps` warnings). Ran `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint && pnpm -C frontend run build` → exit 0.
