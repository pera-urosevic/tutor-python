# Repository cleanup [DONE]

## Description

Record the repository-wide cleanup from commit `4651bb0`: add a project README, make the package installable by `uv` through hatchling, select the OpenAI-compatible provider explicitly in `build_chat_model`, include the caught exception in user-facing error toasts, and ignore editor backup files. Application behavior outside provider selection and toast text must not change.

## Files

- `.gitignore`
- `README.md`
- `pyproject.toml`
- `uv.lock`
- `app/chains.py`
- `app/main.py`

## Checklist

- [x] Add `README.md` covering requirements, setup, running, keybindings, configuration, and development checks
- [x] Declare `hatchling` as the build backend and set the wheel package to `app`
- [x] Pass `model_provider="openai"` from `build_chat_model` so a bare model id resolves
- [x] Append the exception text to the load, generate, and save error toasts
- [x] Ignore editor backup files with `*~.*` in `.gitignore`
- [x] Run the project checks and confirm they pass

## Verification

- Command: `uv run pytest`
- Expect: `all tests pass`
- Manual: `none`

## Notes

The cleanup is committed; this task records it for the task history. `chat_model` now names the server-side model only (for example `Gemma4`), so the README and `Settings` default use bare ids rather than `provider:model` strings. Test expectations for the provider argument and the exception-bearing toast text are updated as part of this cleanup. Do not change reader, audio, or persistence behavior.

- Applied 2026-12-07: `README.md` added with requirements, setup, running, keybindings, configuration, and development sections.
- Applied 2026-12-07: `pyproject.toml` gained a hatchling `[build-system]` and `[tool.hatch.build.targets.wheel] packages = ["app"]`; `uv.lock` now records the project as editable.
- Applied 2026-12-07: `app/chains.py` passes `model_provider="openai"` to `init_chat_model`; `app/main.py` appends the exception to the load, generate, and save error toasts.
- Applied 2026-12-07: `.gitignore` ignores `*~.*` editor backup files; `uv run pytest`, `ruff check .`, `ruff format --check .`, and `pyright .` pass.
