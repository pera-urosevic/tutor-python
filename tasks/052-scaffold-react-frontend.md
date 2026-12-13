# Scaffold Vite React TypeScript frontend served at /react [DONE]

## Description

Add a Vite + React + TypeScript frontend that builds into `app/web/static/react/` and is served by FastAPI at `GET /react`, with a placeholder App that fetches `GET /api/story` from task 050 and shows the resulting state. The HTMX page at `/` stays live and untouched; `/react` is a parallel preview until the cutover in task 057.

## Files

- `frontend/package.json`
- `frontend/package-lock.json`
- `frontend/vite.config.ts`
- `frontend/tsconfig.json`
- `frontend/index.html`
- `frontend/src/main.tsx`
- `frontend/src/api.ts`
- `frontend/src/App.tsx`
- `frontend/src/App.test.tsx`
- `frontend/src/test-setup.ts`
- `app/web/static/react/index.html` (built output, committed)
- `.gitignore`
- `app/web/app.py`
- `tests/web/test_react_shell.py`

## Checklist

- [x] Initialize the frontend with pinned versions of `react`, `react-dom`, `vite`, `@vitejs/plugin-react`, and `typescript`, plus `vitest`, `jsdom`, `@testing-library/react`, and `@testing-library/jest-dom` as dev dependencies, with scripts `dev`, `build` (`tsc --noEmit && vite build`), `typecheck` (`tsc --noEmit`), and `test` (`vitest run`) (check: `frontend/package.json` lists the pinned versions and scripts)
- [x] Configure Vite with `base: "/static/react/"`, `build.outDir` pointing at `app/web/static/react` with `emptyOutDir: true`, the React plugin, and Vitest with the `jsdom` environment and `src/test-setup.ts` (check: `npm --prefix frontend run build` writes `index.html` and hashed assets under `app/web/static/react/`)
- [x] Keep `/static/style.css`, the favicon links, and the web manifest link from `templates/base.html` in `frontend/index.html` so the preview page is styled (check: built `index.html` contains `/static/style.css`)
- [x] Render a placeholder `App` that fetches `/api/story` on mount and shows the app heading plus the returned `state` (check: `npm --prefix frontend test` passes a test rendering a mocked ready state)
- [x] Add `GET /react` in `app/web/app.py` returning the built `index.html` via `FileResponse`, with a clear 404 detail when the build is missing, without changing `GET /` (check: `TestClient` gets 200 at `/react` and the HTMX markers still appear at `/`)
- [x] Ignore `frontend/node_modules/` in `.gitignore` while committing the built output, and cover the shell with `tests/web/test_react_shell.py` (check: `/react` HTML contains `id="root"` and a `/static/react/assets/` script that also returns 200)

## Verification

- Command: `npm --prefix frontend run build && npm --prefix frontend test && npm --prefix frontend run typecheck && uv run pytest tests/web/test_react_shell.py -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Assume Node 20+ (the dev machine has Node 26). Pin exact versions in `package.json` and commit `package-lock.json`; do not add Prettier or ESLint in this task — hand-format frontend code with tabs and double quotes to match the repo.
- The built output under `app/web/static/react/` is committed so `uv run tutor` works without Node after cloning; `emptyOutDir` may only clear that directory, never the rest of `app/web/static/` (favicons, `style.css`).
- In `app/web/app.py` add only the `/react` route (and its `FileResponse` import); do not modify templates, `static/app.js`, `static/style.css`, or any existing route.
- Type the `/api/story` fetch response in `frontend/src/api.ts` mirroring the task 050 shape; later tasks extend this file instead of redefining types in components.
- Depends on task 050; tasks 053-056 replace the placeholder App piece by piece.
- `frontend/package.json`/`package-lock.json`: pinned conservative set (`react`/`react-dom` 19.1.0 as dependencies; `vite` 7.1.7, `@vitejs/plugin-react` 5.0.4, `typescript` 5.8.3, `vitest` 3.2.4, `jsdom` 26.1.0, `@testing-library/react` 16.3.0, `@testing-library/jest-dom` 6.6.3, plus `@types/react` 19.1.8/`@types/react-dom` 19.1.6 required for `tsc` as dev dependencies) with `dev`/`build`/`typecheck`/`test` scripts; verified pins and scripts in `package.json` and a generated lockfile via `npm --prefix frontend install`.
- `frontend/vite.config.ts`/`tsconfig.json`/`src/test-setup.ts`: set `base: "/static/react/"`, `build.outDir` to `app/web/static/react` with `emptyOutDir: true`, the React plugin, and Vitest `jsdom` with the `src/test-setup.ts` setup; `npm --prefix frontend run build` writes `index.html` and hashed assets under `app/web/static/react/` leaving the rest of `static/` intact.
- `frontend/index.html`: kept `/static/style.css`, the favicon links, and the web manifest link from `templates/base.html` (title `Tutor`, `<div id="root">`); built `index.html` contains `/static/style.css`.
- `frontend/src/api.ts`/`App.tsx`/`main.tsx`/`App.test.tsx`: `api.ts` mirrors the task 050 shape (`StoryStateResponse` etc.) with `fetchStory()`; placeholder `App` fetches `/api/story` on mount and shows the `Tutor` heading plus the returned `state`; `npm --prefix frontend test` passes the mocked ready-state test.
- `app/web/app.py`: added only `GET /react` returning the built `index.html` via `FileResponse` (`REACT_INDEX_FILE`) with 404 detail `React frontend build not found` when the build is missing, without changing `GET /`; `TestClient` gets 200 at `/react` and the HTMX markers still appear at `/`.
- `.gitignore`/`tests/web/test_react_shell.py`: ignored `frontend/node_modules/` while committing the built output and covered the shell (200 with `id="root"` and a `/static/react/assets/` script that also returns 200, HTMX intact at `/`, missing-build 404); full verification `npm --prefix frontend run build && npm --prefix frontend test && npm --prefix frontend run typecheck && uv run pytest tests/web/test_react_shell.py -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (1 frontend test, 3 shell tests, all ruff/pyright checks passed).
