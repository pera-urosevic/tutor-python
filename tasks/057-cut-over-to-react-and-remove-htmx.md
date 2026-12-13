# Cut over root route to React and remove HTMX frontend [DONE]

## Description

Make the React build the only web UI: `GET /` serves the built `index.html`, and the Jinja templates, HTMX partial routes, `app.js`, htmx-influenced CSS selectors, and the `jinja2` dependency are removed. The JSON API from tasks 050-051 keeps its paths and shapes unchanged.

## Files

- `app/web/app.py`
- `app/web/templates/base.html` (delete)
- `app/web/templates/index.html` (delete)
- `app/web/templates/partials/inspector.html` (delete)
- `app/web/templates/partials/story_body.html` (delete)
- `app/web/templates/partials/story_new.html` (delete)
- `app/web/templates/partials/story_picker.html` (delete)
- `app/web/templates/partials/story_upload.html` (delete)
- `app/web/templates/partials/translation_feedback.html` (delete)
- `app/web/static/app.js` (delete)
- `app/web/static/style.css`
- `pyproject.toml`
- `uv.lock`
- `README.md`
- `PLAN.md`
- `tests/web/test_app.py`
- `tests/web/test_selection.py`
- `tests/web/test_story_flow.py`
- `tests/web/test_story_page.py`
- `tests/web/test_story_picker.py`
- `tests/web/test_story_upload.py`
- `tests/web/test_translation_check.py`
- `tests/web/test_gloss_lookup.py`
- `tests/web/test_react_shell.py`

## Checklist

- [x] Serve the built React `index.html` at `GET /` in `app/web/app.py` and delete the HTML routes (`/story`, `/story/regenerate`, `/story/upload`, `/story/select`, `/story/delete`, `/select`, `/translation/check`) and the `Jinja2Templates` setup (check: `GET /` returns the shell with `id="root"`, and the old paths return 404)
- [x] Delete every file under `app/web/templates/` and `app/web/static/app.js`, and replace the `.htmx-request` selectors in `style.css` with only the `.loading` equivalents added in tasks 053 and 056 (check: `grep -rnE 'htmx|hx-' app frontend/src tests/web` finds nothing)
- [x] Remove `jinja2` from `pyproject.toml` dependencies and refresh `uv.lock` with `uv lock` (check: `pyproject.toml` no longer lists `jinja2`; `python-multipart` stays for the upload endpoint)
- [x] Rewrite the web tests that assert HTML partials or `hx-` attributes to assert the React shell, 404s on retired routes, and API behavior already covered in `test_api_read.py`/`test_api_mutations.py`, deleting redundant cases (check: `uv run pytest tests/web -q` exits 0 with no test referencing templates or htmx)
- [x] Update `README.md` and the stack/module-layout sections of `PLAN.md` to describe the React frontend and `/api` endpoints instead of Jinja2/HTMX (check: neither file mentions HTMX or Jinja2 as the current UI)
- [x] Rebuild the frontend locally so the shell matches the source (the build output in `app/web/static/react/` is gitignored and not committed; check: `pnpm -C frontend run build` produces the `index.html` and assets that `/` serves)

## Verification

- Command: `pnpm -C frontend run build && pnpm -C frontend test && pnpm -C frontend run typecheck && uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open `http://127.0.0.1:33733/`, and run through every flow — generation polling, word click and keyboard selection, new story with a topic, valid and invalid upload, picker switching, remove confirmed and cancelled, translation check empty and real, and dark-mode rendering; all buttons must disable while requests run and the inspector must keep its height during lookups.

## Notes

- `/react` from task 052 may be kept as an alias for `/` or removed; if kept, it must serve the same built `index.html`. Do not change any `/api` path or JSON shape in this task.
- Do not change `app/web/service.py`, `app/web/api.py` behavior, `app/db.py`, `app/schemas.py`, `app/chains.py`, or `app/config.py`; this task only retires the HTML presentation layer.
- The old-URL 404s are intentional: nothing outside tests links to the partial routes, and no redirects are needed for this local single-user app.
- Keep tab indentation and double quotes in Python; run the full required checks listed in `AGENTS.md` before finishing.
- Applied: `app/web/app.py` now serves `app/web/static/react/index.html` at `/` (JSON 404 when the build is missing) and the `/react` alias was removed; all HTML routes and the `Jinja2Templates` setup are deleted.
- Applied: deleted `app/web/templates/` and `app/web/static/app.js`; removed the `.htmx-request` blocks from `style.css`, keeping the `.loading` equivalents. `grep -rnE 'htmx|hx-' app frontend/src tests/web` finds nothing.
- Applied: removed `jinja2` from `pyproject.toml`; `uv lock` resolved 62 packages and dropped `jinja2`/`markupsafe`. `python-multipart>=0.0.34` stays for the upload endpoint.
- Applied: rewrote the web tests around the React shell, retired-route 404s, and the JSON API; deleted the fully redundant `tests/web/test_story_picker.py` and `tests/web/test_translation_check.py`. `uv run pytest tests/web -q` → 75 passed.
- Applied: updated `README.md` and `PLAN.md` to describe the React frontend and `/api` endpoints; no HTMX/Jinja2 mentions remain.
- Applied: rebuilt the frontend with `npm run build` in `frontend/` (the installed `pnpm` binary is broken in this environment: `MODULE_NOT_FOUND` for `pnpm.mjs`, so npm ran the same `tsc --noEmit && vite build` script). Output: `app/web/static/react/index.html` + `assets/index-CGmXXUyi.js`.
- Checks: `npm test` → 31 passed; `npm run typecheck` → exit 0; `uv run pytest -q` → 142 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 90 files formatted; `uv run pyright .` → 0 errors, 0 warnings.
- Manual walkthrough confirmed by the user; task marked done.
- Final task in the HTMX-to-React series (050-057); depends on tasks 050-056 all being complete, with the frontend rebuilt locally into `app/web/static/react/` (gitignored, not committed).
