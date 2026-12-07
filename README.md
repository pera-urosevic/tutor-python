# Tutor

A terminal UI (TUI) language tutor built with [Textual](https://textual.textualize.io/). It generates short stories in your target language, lets you read them word by word, glosses words on demand, and pronounces them with text-to-speech.

- Stories are generated with LangChain using an OpenAI-compatible chat model.
- Stories and glosses are persisted in SQLite.
- Speech is synthesized with [Piper](https://github.com/rhasspy/piper) and played through `sounddevice` (with an `mpv` fallback, or silent mode when no audio backend is available).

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

or, equivalently:

```bash
uv run python -m app
```

## Keybindings

| Key            | Action          |
| -------------- | --------------- |
| `q`            | Quit            |
| `tab`          | Focus inspector |
| `left` / `p`   | Previous word   |
| `right` / `n`  | Next word       |
| `enter`        | Pronounce word  |
| `s`            | Read sentence   |
| `r`            | New story       |

## Configuration

Settings are loaded from `~/.config/tutor/config.toml` (all keys optional), and any `TUTOR_<SETTING>` environment variable overrides the file value. For example:

```toml
target_lang = "es"
native_lang = "en"
chat_model = "gemma4"
piper_model = "~/.local/share/piper/en_US-lessac-medium.onnx"
piper_voice = "en_US-lessac-medium"
```

| Setting        | Default                                        |
| -------------- | ---------------------------------------------- |
| `target_lang`  | `es`                                           |
| `native_lang`  | `en`                                           |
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
