# Add configuration module

## Description

Add `app/config.py` with a `Settings` dataclass and a `load_config()` function that reads `~/.config/tutor/config.toml` (stdlib `tomllib`) and applies `TUTOR_*` environment overrides on top. This is the single source for language, model, audio, and path settings used by every other module.

## Files

- `app/config.py`

## Checklist

- [ ] Define a `Settings` dataclass with `target_lang`, `native_lang`, `chat_model`, `base_url`, `piper_model`, `piper_voice`, `db_path`, and `cache_dir`
- [ ] Implement `load_config()` merging defaults, the TOML file, and `TUTOR_*` environment variables
- [ ] Expand `~` in path-valued fields
- [ ] Confirm defaults load when no config file exists

## Verification

- Command: `python3 -c "from app.config import load_config; c = load_config(); print(c.target_lang, c.db_path)"`
- Expect: `exit 0`
- Manual: `none`

## Notes

Default `chat_model` to `openai:Gemma4` and read `base_url` from `OPENAI_BASE_URL` so the app is local-first. Do not read or store secrets in `Settings`; `OPENAI_API_KEY` is read from the environment. Run the project checks before completion.
