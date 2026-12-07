# Tutor

A web-based language tutor built with [FastAPI](https://fastapi.tiangolo.com/), [Jinja2](https://jinja.palletsprojects.com/), and [HTMX](https://htmx.org/). It generates short stories in your target language, lets you read them word by word, and glosses words on demand.

- Stories are generated with LangChain using an OpenAI-compatible chat model.
- Stories and glosses are persisted in SQLite.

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

Settings are loaded from `~/.config/tutor/config.toml` (all keys optional), and any `TUTOR_<SETTING>` environment variable overrides the file value. For example:

```toml
target_lang = "es"
native_lang = "en"
level = "intermediate"
chat_model = "gemma4"
```

| Setting        | Default                                        |
| -------------- | ---------------------------------------------- |
| `target_lang`  | `es`                                           |
| `native_lang`  | `en`                                           |
| `direction`    | `ltr` (story text direction: `ltr` or `rtl`)    |
| `level`        | `intermediate` (story level: `beginner`, `intermediate`, `advanced`, `proficient`, `fluent`) |
| `lookup_url`   | `https://translate.google.com/?text={word}` (inspector word link; `{word}` is replaced with the selected word, empty hides the link) |
| `chat_model`   | `gemma4`                                       |
| `base_url`     | `$OPENAI_BASE_URL`                              |
| `db_path`      | `~/.local/share/tutor/tutor.db`                 |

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
