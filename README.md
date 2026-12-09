# Tutor

![README.png](README.png)

A web-based language tutor built with [FastAPI](https://fastapi.tiangolo.com/), [Jinja2](https://jinja.palletsprojects.com/), and [HTMX](https://htmx.org/). It generates short stories in your target language, lets you read them word by word, and glosses every word when the story is generated or uploaded.

- Stories are generated with LangChain using an OpenAI-compatible chat model.
- Stories and glosses are persisted in SQLite.
- Developed with [Qwen4-35B-A3B](https://huggingface.co/blog/qwen4), [OpenCode](https://opencode.ai/), and [plan & develop skills](https://github.com/pera-urosevic/skills)

## Requirements

- Python >= 3.15
- [uv](https://docs.astral.sh/uv/)
- An OpenAI-compatible chat model endpoint for story generation and glossing

## Setup

Install dependencies and sync the environment:

```bash
uv sync
```

## Running

```bash
uv run tutor
```

Then open <http://127.0.0.1:33733> in your browser. The equivalent module form is:

```bash
uv run python -m app
```

## Interaction

- Click a word to select it and show its gloss in the inspector.
- Use the arrow keys (or `n` / `p`) to move the selection word by word.
- Press `Escape` to clear the selection.

## Configuration

Settings are resolved in three layers, each overriding the previous one:

1. Built-in defaults (see the table below).
2. The TOML file at `~/.config/tutor/config.toml`. All keys are optional; only top-level string values are read, and unknown keys or non-string values are ignored.
3. Environment variables named `TUTOR_<SETTING>` (the setting name in uppercase), one per setting.

For example:

```toml
target_lang = "es"
native_lang = "en"
level = "intermediate"
chat_model = "gemma4"
```

Notes:

- `direction` and `level` are validated: an invalid value raises `ValueError` at startup instead of being silently ignored.
- `db_path` supports `~`, which is expanded to your home directory. Its parent directory is created automatically on first run.
- Story generation and glossing call an OpenAI-compatible endpoint (`chat_model` names the server-side model, the provider is always `openai`). Authentication uses the `OPENAI_API_KEY` environment variable, which is not a `Settings` field.

| Setting       | Environment variable | Default                                     | Description                                                                                                                                                       |
| ------------- | -------------------- | ------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `target_lang` | `TUTOR_TARGET_LANG`  | `es`                                        | Language code of the stories you are learning (e.g. `es`, `de`). Sent to the model as its full language name.                                                     |
| `native_lang` | `TUTOR_NATIVE_LANG`  | `en`                                        | Your native language code; word glosses and translations are produced in this language.                                                                           |
| `direction`   | `TUTOR_DIRECTION`    | `ltr`                                       | Text direction of the story. Must be `ltr` or `rtl`; any other value is rejected.                                                                                 |
| `level`       | `TUTOR_LEVEL`        | `intermediate`                              | Story difficulty. Must be one of `beginner`, `intermediate`, `advanced`, `proficient`, `fluent`; any other value is rejected.                                     |
| `lookup_url`  | `TUTOR_LOOKUP_URL`   | `https://translate.google.com/?text={word}` | Inspector lookup links. The `{word}` placeholder is replaced with the URL-encoded selected word or full sentence; any other braces stay literal. Set to `""` to hide the links. |
| `chat_model`  | `TUTOR_CHAT_MODEL`   | `gemma4`                                    | Server-side model id used for story generation and glossing.                                                                                                      |
| `base_url`    | `TUTOR_BASE_URL`     | `$OPENAI_BASE_URL`                          | Base URL of the OpenAI-compatible chat model endpoint. Defaults to the `OPENAI_BASE_URL` environment variable, and is empty when that is unset.                   |
| `db_path`     | `TUTOR_DB_PATH`      | `~/.local/share/tutor/tutor.db`             | SQLite database file where generated stories and cached glosses are persisted. `~` is expanded; the parent directory is created if missing.                       |

## Development

Run the tests:

```bash
uv run pytest
```

Run linting and type checking:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright .
```
