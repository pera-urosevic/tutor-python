# M6: Polish [DONE]

## Description

Complete the M6 polish slice: build static assets and manifest into `backend/web/static/react/`, verify ErrorBoundary and app-shell serving, run full backend and frontend check suites, and commit the verified tree.

## Files

- `frontend/**`
- `backend/web/static/react/**` generated output
- `backend/web/static/**` manifest/icons
- `backend/web/app.py`
- `tests/web/test_react_shell.py`
- `build.sh`

## Checklist

- [x] Build production frontend assets into `backend/web/static/react/` and confirm `index.html` and referenced assets exist
- [x] Verify manifest/icons and FastAPI static-shell serving test pass
- [x] Confirm ErrorBoundary and landing tests pass
- [x] Run full backend and frontend required checks with no errors or warnings
- [x] Initialize git if needed and commit the verified tree without generated/ignored artifacts

## Verification

- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright . && pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint && pnpm -C frontend run build && test -f backend/web/static/react/index.html && git rev-parse --is-inside-work-tree`
- Expect: `exit 0`
- Manual: confirm `git status --short` is clean after the commit

## Notes

Run after M1–M5. Do not commit `archive`, `.venv`, databases, keys, caches, `node_modules`, or generated static output if ignored. All checks must complete with no errors or warnings.

- Item 1: Ran `pnpm -C frontend run build`; produced `backend/web/static/react/index.html` plus hashed CSS/JS assets and confirmed all referenced `/static/...` assets exist.
- Item 2: Strengthened `tests/web/test_react_shell.py` to assert built index assets and every manifest icon are served; `uv run pytest tests/web/test_react_shell.py` → 2 passed (ruff/pyright clean).
- Item 3: Ran `pnpm -C frontend exec vitest run src/components/ErrorBoundary.test.tsx src/components/LandingPage.test.tsx` → 6 passed.
- Item 4: Ran full required suite (`uv run pytest`, ruff check/format, pyright, frontend test/typecheck/lint/build) → exit 0; backend 132 passed, frontend 138 passed, pyright 0 errors.
- Item 5: Committed the verified tree (`tests/web/test_react_shell.py`, this task file); generated `backend/web/static/react/`, `node_modules`, caches, and `.venv` remain ignored; confirmed `git status --short` clean.
