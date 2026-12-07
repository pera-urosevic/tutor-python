# Tutor

A web-based language tutor built with [FastAPI](https://fastapi.tiangolo.com/), [Jinja2](https://jinja.palletsprojects.com/), and [HTMX](https://htmx.org/). It generates short stories in your target language, lets you read them word by word, glosses words on demand, and pronounces them with text-to-speech.

- Stories are generated with LangChain using an OpenAI-compatible chat model.
- Stories and glosses are persisted in SQLite.
- Speech is synthesized server-side with [Piper](https://github.com/rhasspy/piper) and played by the browser.

## Requirements

- Python >= 3.15
- [uv](https://docs.astral.sh/uv/)
- A Piper voice model (e.g. `en_US-lessac-medium.onnx`) for text-to-speech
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
- Press `Enter` to play the selected word's pronunciation.
- Press `s` to play the whole sentence.
- Press `Escape` to clear the selection.

Audio is synthesized by the server and played through a hidden `<audio>` element, so no local audio backend is required beyond the browser.

## Configuration

Settings are loaded from `~/.config/tutor/config.toml` (all keys optional), and any `TUTOR_<SETTING>` environment variable overrides the file value. For example:

```toml
target_lang = "es"
native_lang = "en"
level = "intermediate"
chat_model = "gemma4"
piper_model = "~/.local/share/piper/en_US-lessac-medium.onnx"
piper_voice = "en_US-lessac-medium"
```

| Setting        | Default                                        |
| -------------- | ---------------------------------------------- |
| `target_lang`  | `es`                                           |
| `native_lang`  | `en`                                           |
| `direction`    | `ltr` (story text direction: `ltr` or `rtl`)    |
| `level`        | `intermediate` (story level: `beginner`, `intermediate`, `advanced`, `proficient`, `fluent`) |
| `chat_model`   | `gemma4`                                       |
| `base_url`     | `$OPENAI_BASE_URL`                              |
| `piper_model`  | `~/.local/share/piper/en_US-lessac-medium.onnx` |
| `piper_voice`  | `en_US-lessac-medium`                          |
| `db_path`      | `~/.local/share/tutor/tutor.db`                 |
| `cache_dir`    | `~/.cache/tutor`                               |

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
