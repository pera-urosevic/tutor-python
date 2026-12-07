# Add configuration module [DONE]

## Description

Add `app/config.py` with a `Settings` dataclass and a `load_config()` function that reads `~/.config/tutor/config.toml` (stdlib `tomllib`) and applies `TUTOR_*` environment overrides on top. This is the single source for language, model, audio, and path settings used by every other module.

## Files

- `app/config.py`
- `tests/test_config.py`

## Checklist

- [x] Define a `Settings` dataclass with `target_lang`, `native_lang`, `chat_model`, `base_url`, `piper_model`, `piper_voice`, `db_path`, and `cache_dir`
- [x] Implement `load_config()` merging defaults, the TOML file, and `TUTOR_*` environment variables
- [x] Expand `~` in path-valued fields
- [x] Confirm defaults load when no config file exists
- [x] Unit tests in `tests/test_config.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `python3 -c "from app.config import load_config; c = load_config(); print(c.target_lang, c.db_path)"`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/test_config.py`
- Command: `uv run pytest tests/test_config.py`
- Cases:
  - defaults load when no config file exists (`target_lang == "es"`, `chat_model == "openai:gemma4"`)
  - TOML file values override defaults
  - `TUTOR_*` environment variables override TOML values
  - non-string TOML values are ignored
  - `~` is expanded in `piper_model`, `db_path`, and `cache_dir`

## Notes

Default `chat_model` to `openai:Gemma4` and read `base_url` from `OPENAI_BASE_URL` so the app is local-first. Do not read or store secrets in `Settings`; `OPENAI_API_KEY` is read from the environment. Run the project checks before completion.

Applied 2026-12-06: created `app/config.py` with the `Settings` dataclass (8 fields, defaults as briefed); `python3 -c "from app.config import Settings; s = Settings(); print(s.target_lang, s.db_path)"` → exit 0 (`es ~/.local/share/tutor/tutor.db`); `ruff check .` → passed; `ruff format --check .` → passed; `uvx pyright .` → 0 errors.

Applied 2026-12-06: added `load_config()` to `app/config.py` (defaults → top-level string keys from `~/.config/tutor/config.toml` → `TUTOR_<FIELD>` env overrides); `python3 -c "from app.config import load_config; c = load_config(); print(c.target_lang, c.db_path)"` → exit 0 (`es ~/.local/share/tutor/tutor.db`); temp-HOME merge check (TOML `target_lang="de"`, `native_lang="it"`, `db_path="/tmp/x.db"` + `TUTOR_TARGET_LANG=fr`) → `fr it /tmp/x.db ~/.cache/tutor`; `ruff check .` → passed; `ruff format --check .` → passed; `uvx pyright .` → 0 errors.

Applied 2026-12-06: `load_config()` now expands `~` with `os.path.expanduser` for `piper_model`, `db_path`, and `cache_dir` after merging; `python3 -c "import os; os.environ['TUTOR_DB_PATH']='~/x.db'; from app.config import load_config; c = load_config(); assert c.db_path == os.path.expanduser('~/x.db') != '~/x.db'; assert not c.cache_dir.startswith('~') and not c.piper_model.startswith('~'); print(c.db_path, c.cache_dir, c.piper_model)"` → exit 0 (`/home/pera/x.db /home/pera/.cache/tutor /home/pera/.local/share/piper/en_US-lessac-medium.onnx`); `ruff check .` → passed; `ruff format --check .` → passed; `uvx pyright .` → 0 errors.

Applied 2026-12-06: confirmed defaults load with no config file; `HOME=$(mktemp -d) python3 -c "from app.config import load_config; c = load_config(); assert c.target_lang == 'es' and c.native_lang == 'en'; print(c.target_lang, c.db_path)"` → exit 0 (`es` + temp-HOME db path); task verification `python3 -c "from app.config import load_config; c = load_config(); print(c.target_lang, c.db_path)"` → exit 0.
