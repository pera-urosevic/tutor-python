# Tutor TUI

## Core Stack

- **TUI:** **Textual** — keyboard-only interaction (no mouse handlers), async workers so LLM/audio work never blocks the UI.
- **LLM orchestration:** **LangChain** with Pydantic structured output. `with_structured_output(...)` on the chat model for plain chains; `create_agent(response_format=...)` if an agent is used. Local-first: the chat model points at a local OpenAI-compatible server via `langchain-openai`, configured with `OPENAI_BASE_URL` and `OPENAI_API_KEY`.
- **Storage:** **SQLite** for stories, glosses, and audio cache metadata.
- **Audio:** **Piper** (local TTS, invoked as the `piper` CLI) + **sounddevice** for playback; **mpv** as fallback. No online TTS.

---

## Architecture & Data Flow

### 1. Story & Metadata Generation (LangChain)

The LLM returns the story and per-sentence glosses in one typed payload:

```python
from pydantic import BaseModel


class WordGloss(BaseModel):
	surface: str
	lemma: str
	translation: str
	pos: str
	pronunciation: str | None = None


class SentencePayload(BaseModel):
	text: str
	glosses: list[WordGloss]


class StoryPayload(BaseModel):
	title: str
	target_lang: str
	native_lang: str
	sentences: list[SentencePayload]
```

- `build_chat_model(settings)` in `app/chains.py` builds the chat model with `init_chat_model(settings.chat_model, model_provider="openai", base_url=settings.base_url)`. Construction makes no server request; the OpenAI-compatible provider keeps the app local-first while `chat_model` names only the server-side model (e.g. `gemma4`).
- Glosses are matched per sentence by normalized surface form (`WordGloss.normalized_surface`: `lower()`, surrounding punctuation stripped with `string.punctuation`), not through a global `dict[str, WordGloss]`: the same surface may carry different meanings in different sentences, and punctuation-attached tokens must still match.
- The reader tokenizes `text` itself; it never assumes the LLM's tokenization matches its own.
- On a miss (unmapped inflection, punctuation, homograph), the fallback runs a contextual lookup with the full sentence: `prompt | chat_model.with_structured_output(WordGloss)`.
- Plain chains have no built-in retry for malformed structured output, so the fallback wraps the call in `try/except` with one retry, then reports failure in the UI instead of crashing.
- Results are cached in SQLite keyed by `(target_lang, native_lang, normalized_token, hash(sentence_context))`.
- In the web app, `/select` (a sync `def`, so FastAPI runs it in a threadpool) falls back to `lookup_missing_gloss` on a miss and returns the inspector partial with the gloss; a failed lookup renders an error message with a retry control, and the request shows an HTMX loading state.
- In the web app, `GET /audio?text=...` reuses `cache_path` when the WAV exists and otherwise calls `app.audio.synthesize` with the configured model, voice, and cache; it returns the WAV with `FileResponse`, a 400 for blank text, and a 503 with a message when synthesis is unavailable or fails. The browser plays the URL through a hidden `<audio>` element on `Enter` (word) and `s` (sentence), so server-side `sounddevice`/`mpv` playback is not used by the web UI.
- Prompt inputs use human-readable language names resolved with `langcodes` (`es` -> `Spanish`); config, SQLite, cache keys, and `StoryPayload` keep the raw language codes.

### 2. Interactive TUI Rendering (Textual)

- **Main pane:** story text rendered as selectable word spans. No mouse bindings and no `@click` links.
- **Cursor:** `left`/`right` arrows (also `n`/`p`) move word by word; `Enter` pronounces the selected word and triggers a gloss lookup if it is missing.
- **Other keys:** `s` reads the current sentence, `Tab` focuses the inspector, `q` quits.
- **Inspector sidebar:** shows `lemma`, contextual `translation`, `pos`, and `pronunciation` from memory. It is updated only via messages posted from workers.
- Word highlighting is driven by a reactive cursor index so the reader and inspector stay in sync.

### 3. Audio Pipeline

- **Fully offline:** Piper synthesizes WAV locally; `sounddevice` plays it. If PortAudio is unavailable, fall back to `mpv` when installed; otherwise disable audio with a visible notice.
- **Playback API:** `read_wav(path)` reads PCM frames with `wave` into a float32 numpy array shaped `(frames, channels)`; `play_wav(path)` calls `sounddevice.play(samples, rate)` then `wait()` so playback finishes before returning. `sounddevice_available()` returns `False` when the import fails (missing PortAudio) instead of raising, so callers can fall back to `mpv` or silent mode. `play(path)` returns a `PlaybackResult` (`PLAYED`, `NO_BACKEND`, `FAILED`): it tries `sounddevice` first, then `mpv --no-video`, and reports `NO_BACKEND` instead of raising when neither is available.
- **On demand + prefetch:** on selection, look up the cache key; if missing, synthesize in the background and prefetch the next sentence while the user reads.
- **Cache:** `~/.cache/tutor/audio/<sha256(text|voice|engine)>.wav`. Hashing avoids collisions from punctuation, case, slashes, and homographs, and includes the voice because changing voice changes the audio.
- **Worker:** `@work(thread=True, exclusive=True)` so rapid navigation cancels stale work instead of stacking playback. Thread workers never touch widgets directly; UI updates go through `call_from_thread` or `post_message`.

### 4. Persistence (SQLite)

```sql
CREATE TABLE stories (
	id INTEGER PRIMARY KEY,
	title TEXT NOT NULL,
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	payload_json TEXT NOT NULL,
	created_at TEXT NOT NULL
);

CREATE TABLE glosses (
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	token TEXT NOT NULL,
	context_hash TEXT NOT NULL,
	lemma TEXT NOT NULL,
	translation TEXT NOT NULL,
	pos TEXT NOT NULL,
	PRIMARY KEY (target_lang, native_lang, token, context_hash)
);

CREATE TABLE audio (
	cache_key TEXT PRIMARY KEY,
	path TEXT NOT NULL,
	text TEXT NOT NULL,
	voice TEXT NOT NULL,
	engine TEXT NOT NULL,
	created_at TEXT NOT NULL
);
```

Migrations are a `PRAGMA user_version` check when the database opens: version 0 creates the tables and sets it to 1.

`Database.save_story(story)` stores `StoryPayload.model_dump_json()` with the title, both languages, and a UTC timestamp; `Database.latest_story()` returns the newest row as `StoryPayload | None`, so a generated story can be reloaded on the next launch.

`Database.put_gloss(target_lang, native_lang, token, context_hash, gloss)` upserts a `WordGloss` into the `glosses` table (`INSERT OR REPLACE`); `Database.get_gloss(...)` returns the cached `WordGloss | None` for the same key, so a fallback contextual lookup is not repeated for the same word in the same sentence context. The surface is reconstructed from the token and `pronunciation` is not persisted (there is no column for it).

`Database.put_audio(cache_key, path, text, voice, engine)` upserts synthesized-audio metadata into the `audio` table (`INSERT OR REPLACE`); `Database.get_audio_path(cache_key)` returns the cached file path as `str | None`, so the same text/voice/engine audio is reused across sessions. Only the path and metadata are stored, never the audio blob.

### 5. Configuration

- `~/.config/tutor/config.toml`, overridable by `TUTOR_*` environment variables.
- Keys: `target_lang`, `native_lang`, `chat_model`, `base_url`, `piper_model`, `piper_voice`, `db_path`, `cache_dir`.
- Precedence: `Settings` defaults → TOML file → `TUTOR_<KEY>` environment variables (e.g. `TUTOR_TARGET_LANG`).
- `~` is expanded in the path fields (`piper_model`, `db_path`, `cache_dir`) after merging.
- `chat_model` defaults to `gemma4`; `base_url` defaults to `OPENAI_BASE_URL`.
- Secrets (only if a hosted model is ever configured) come from environment variables and are never stored in the config file.

### 6. Error Handling

- LLM failure → toast + inspector shows the error and a retry hint; the app keeps running.
- TTS/playback failure → toast; navigation continues.
- Missing Piper model or audio backend → start in silent mode with a clear status message.
- SQLite errors are logged; a corrupt cache can be deleted and rebuilt.

---

## Testing

- **Framework:** `pytest` as a dev dependency in `[dependency-groups].dev`, with `pytest-asyncio` for async Textual tests. Run the suite with `uv run pytest`.
- **Every feature ships tests:** a task is not complete until its test file passes. Tasks with manual verification still require the automated tests listed in their `Tests` section.
- **Isolated and fast:** LLM calls, Piper, `sounddevice`/`mpv`, and subprocesses are mocked or faked. The suite needs no network, no audio device, no Piper binary, and no model server.
- **Fixtures:** SQLite tests use a temporary database from pytest's `tmp_path`; configuration tests isolate `HOME` and `TUTOR_*` variables with `monkeypatch`.
- **UI:** Textual widgets and app flows are exercised with `App.run_test()`/Pilot where practical.
- **Required checks for every task:** `uv run pytest`, `ruff check .`, `ruff format --check .`, and `pyright .`.

## Module Layout

```text
app/
├── __init__.py
├── __main__.py      # python -m app
├── main.py          # Textual App, screens, keybindings
├── config.py        # TOML + env configuration
├── chains.py        # LangChain story generator & fallback word translator
├── schemas.py       # Pydantic models for structured LLM output
├── text.py          # Tokenization & normalization helpers
├── audio.py         # Piper synthesis & non-blocking playback
├── db.py            # SQLite persistence (stories, glosses, audio cache)
├── web/
│   ├── __init__.py
│   ├── app.py       # FastAPI app factory + tutor-web entry point
│   ├── service.py   # Story lookup and gloss matching for the web routes
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   └── partials/
│   │       └── inspector.html
│   └── static/
│       ├── app.js
│       └── style.css
└── widgets/
    ├── __init__.py
    ├── reader.py    # Keyboard-selectable story view
    └── inspector.py # Translation & grammar side panel

tests/               # mirrors app/; one test file per module
├── conftest.py      # shared fixtures (temporary Database)
├── test_package.py
├── test_config.py
├── test_schemas.py
├── test_text.py
├── test_db.py
├── test_chains.py
├── test_audio.py
├── test_main.py
├── web/
│   ├── conftest.py
│   ├── test_app.py
│   ├── test_audio.py
│   ├── test_gloss_lookup.py
│   ├── test_selection.py
│   └── test_story_page.py
└── widgets/
    ├── test_reader.py
    └── test_inspector.py
```

## Dependencies & Entry Point

- `pyproject.toml` dependencies: `textual`, `langchain`, `langchain-core`, `langchain-openai` (default provider), `pydantic`, `sounddevice`, `numpy`.
- Web dependencies: `fastapi`, `uvicorn`, `jinja2` (templates), `python-multipart` (form fields), HTMX from the CDN in `base.html`.
- Dev dependencies (`[dependency-groups].dev`): `pytest`, `pytest-asyncio`, `httpx` (FastAPI test client).
- `[project.scripts]` → `tutor = "app.main:main"` (plus `python -m app` via `__main__.py`); `tutor-web = "app.web.app:main"` launches the browser frontend with Uvicorn.
- Piper is an external binary with a downloaded voice model; `sounddevice` needs PortAudio. Both are documented as system prerequisites so the app stays fully offline after setup.
- `requires-python = ">=3.15"` stays as configured.

## Relevant Links

- [LangChain Structured Output Docs](https://docs.langchain.com/oss/python/langchain/structured-output)
- [Textual TUI Framework](https://textual.textualize.io/)
- [Piper TTS](https://github.com/rhasspy/piper)
