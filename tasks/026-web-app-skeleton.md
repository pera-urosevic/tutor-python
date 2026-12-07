# Add FastAPI web app skeleton [DONE]

## Description

Add FastAPI, Uvicorn, Jinja2, and HTMX as the foundation for the browser frontend: create an `app/web` package with an injectable `create_app(settings)` factory, a base layout and index page, static CSS, and a `tutor-web` console script. The existing Textual TUI stays untouched in this task.

## Files

- `pyproject.toml`
- `uv.lock`
- `app/web/__init__.py`
- `app/web/app.py`
- `app/web/templates/base.html`
- `app/web/templates/index.html`
- `app/web/static/style.css`
- `tests/web/conftest.py`
- `tests/web/test_app.py`

## Checklist

- [x] Add `fastapi`, `uvicorn`, and `jinja2` to project dependencies and `httpx` to the dev group in `pyproject.toml`, then run `uv sync` (check: `pyproject.toml` lists them and `uv.lock` is updated)
- [x] Create `create_app(settings: Settings | None = None)` in `app/web/app.py`, mounting `StaticFiles` at `/static` and Jinja templates from `app/web/templates` (check: `TestClient(create_app()).get("/")` returns 200)
- [x] Render a base layout and index page with the app title and a link to the stylesheet (check: response HTML contains the title and `/static/style.css`)
- [x] Add `tutor-web = "app.web.app:main"` under `[project.scripts]` without changing the existing `tutor` entry (check: `pyproject.toml` contains both entries)
- [x] Add a `client` fixture in `tests/web/conftest.py` and tests covering the home page and static asset (check: `uv run pytest tests/web -q` exits 0)

## Verification

- Command: `uv run pytest tests/web -q`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/web/test_app.py`
- Command: `uv run pytest tests/web -q`
- Cases:
  - `GET /` returns 200 and includes the page title
  - `GET /static/style.css` returns 200 with `text/css`
  - `pyproject.toml` declares both `tutor` and `tutor-web` scripts

## Notes

Do not modify `app/main.py` or `app/widgets/`; the TUI is removed in task 032. `create_app` must accept an injected `Settings` so tests do not read the user's `~/.config/tutor/config.toml`. Keep generated code formatted with tabs and double quotes. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Added `app/web` (`create_app` factory, base/index templates, static CSS), `tutor-web` script, FastAPI/Uvicorn/Jinja2 + dev `httpx`, and `tests/web`; `uv run pytest tests/web -q` → 3 passed; `ruff check`, `ruff format --check`, `pyright` → clean.

