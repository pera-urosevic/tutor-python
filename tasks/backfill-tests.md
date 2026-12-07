# Backfill unit tests for existing modules

## Description

Introduce pytest as the project's test framework, document the testing conventions in `PLAN.md`, add a `Tests` section to every task in `tasks/`, and write unit tests for the modules that already exist (`app/config.py`, `app/schemas.py`, `app/text.py`, `app/db.py`, `app/chains.py`) so tasks 001–011 gain automated coverage. Tasks 001–011 stay `[DONE]`; this task is unnumbered because it is cross-cutting.

## Files

- `PLAN.md`
- `pyproject.toml`
- `tasks/*.md`
- `tests/conftest.py`
- `tests/test_package.py`
- `tests/test_config.py`
- `tests/test_schemas.py`
- `tests/test_text.py`
- `tests/test_db.py`
- `tests/test_chains.py`

## Checklist

- [x] Add `pytest` and `pytest-asyncio` to `[dependency-groups].dev` and configure pytest in `pyproject.toml`
- [x] Add the Testing section and `tests/` layout to `PLAN.md`
- [x] Add a Tests section to every task in `tasks/`
- [x] Add `tests/conftest.py` with the shared temporary `Database` fixture
- [x] Add `tests/test_package.py` for task 001
- [x] Add `tests/test_config.py` for task 002
- [x] Add `tests/test_schemas.py` for task 003
- [x] Add `tests/test_text.py` for task 004
- [x] Add `tests/test_db.py` covering tasks 005–008
- [x] Add `tests/test_chains.py` covering tasks 009–011 with the chat model mocked
- [x] Run `uv run pytest` and confirm all tests pass
- [x] Run `ruff check .`, `ruff format --check .`, and `pyright .`

## Verification

- Command: `uv run pytest`
- Expect: `all tests pass`
- Manual: `none`

## Notes

Do not change application behavior; this task only adds tests and documentation. Mock every LLM, Piper, audio, and subprocess call so the suite runs offline and without audio hardware. Existing tasks 001–011 keep their `[DONE]` markers.

- Applied 2026-12-07: added `pytest` and `pytest-asyncio` to `[dependency-groups].dev` in `pyproject.toml` plus `[tool.pytest.ini_options]` with `asyncio_mode = "auto"`; added the Testing section, `tests/` layout, and dev-dependency line to `PLAN.md`.
- Applied 2026-12-07: added a `Tests` section (test file, command, cases) to all 23 existing task files and a test checklist item to each open task; done tasks 001–011 stay `[DONE]` and got a checked backfill item instead.
- Applied 2026-12-07: wrote `tests/conftest.py` (temporary `Database` fixture) and `tests/test_package.py`, `tests/test_config.py`, `tests/test_schemas.py`, `tests/test_text.py`, `tests/test_db.py`, `tests/test_chains.py`, covering tasks 001–011 with the chat model and providers mocked.
- Applied 2026-12-07: `uv run pytest` → 45 passed; `ruff check .`, `ruff format --check .`, and `pyright .` → all clean.
