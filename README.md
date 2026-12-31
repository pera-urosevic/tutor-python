# Tutor V2

![README-logo.png](README-logo.png)

A web-based language tutor built with [FastAPI](https://fastapi.tiangolo.com/) and a [React](https://react.dev/) frontend (Vite + TypeScript). It generates short stories in your target language, lets you read them word by word, glosses every word when the story is generated or uploaded, gives feedback on your translation, and includes a Words mode for guessing missing words in story sentences.

- Stories are generated with LangChain using an OpenAI-compatible chat model.
- Profiles, stories, glosses, and sentence audio are persisted in SQLite.
- Translation practice is reviewed by the same chat model.
- Words rounds reuse saved stories and highlight one missing word with five gloss-cache distractors.
- Developed with [Qwen4-35B-A3B](https://huggingface.co/blog/qwen4), [OpenCode](https://opencode.ai/), and [plan & develop skills](https://github.com/pera-urosevic/skills)

## Interaction

- Start on the landing page and choose **Stories**, **Words**, or **Profiles** from the menu.
- On **Profiles**, add, edit, activate, or delete settings profiles. The active profile is used immediately, without a restart.
- Click a word to select it and show its gloss in the inspector.
- Use the arrow keys (or `n` / `p`) to move the selection word by word.
- Press `Escape` to clear the selection.
- Type a topic and press **New story** to generate one, or upload a `.txt` story.
- Use the story picker to switch saved stories, and **Remove** to delete the one on screen.
- The inspector links the selected word and its sentence to `lookup_url`, including when a gloss is missing.
- Type your translation below the story and press **Check**: the previous feedback is cleared and the verdict plus corrections appear below the button.
- The theme follows your desktop light/dark preference.
- In **Words**, choose the word that completes the underlined sentence; a wrong choice is disabled with negative feedback, while a correct choice fills the blank and automatically advances to the next round after a short delay.

## Screenshots

### Example Story

![README-1.png](README-1.png)

### Example Translation Feedback

![README-2.png](README-2.png)

### Example Words Quiz

![README-3.png](README-3.png)

### Example Profiles

![README-4.png](README-4.png)

## Requirements

- Python >= 3.15
- [uv](https://docs.astral.sh/uv/)
- Node 20.19+ or 22.12+ and [pnpm](https://pnpm.io/) (only to build the React frontend)
- An OpenAI-compatible chat model endpoint for story generation, glossing, and translation feedback
- The local `tts` CLI for sentence audio (if missing or failing, audio is skipped without failing the story)

## Setup

Install dependencies and sync the environment:

```bash
uv sync
```

Build the React frontend (the output in `backend/web/static/react/` is gitignored, so this step is required on a fresh clone):

```bash
pnpm -C frontend install
pnpm -C frontend run build
```

## Running

```bash
uv run tutor
```

Then open <http://127.0.0.1:33733> in your browser. The equivalent module form is:

```bash
uv run python -m backend
```

`uv run tutor-web` is an alias for the same entry point.

## Configuration

Settings live in profiles inside the local SQLite database, and the active profile is what the app uses. Open **Profiles** from the landing page to manage them; changes to the active profile take effect immediately, without a restart.

The database location is the only environment setting:

| Environment variable | Default                         | Description                                                                                                                       |
| -------------------- | ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `TUTOR_DB_PATH`      | `~/.local/share/tutor/tutor2.db` | SQLite database file for profiles, stories, sentence audio, and cached glosses. `~` is expanded and the parent directory is created when missing. |

Notes:

- `direction` and `level` are validated when a profile is saved: an invalid value returns `422` instead of being silently ignored.
- `llm_timeout` is the per-request timeout in seconds for chat model calls; the total retry deadline for those calls (story generation, glossing, and translation checking) is twice that. It must be a positive number.
- `lookup_url` is the URL template for the inspector links: `{word}` is replaced with the URL-encoded selected word or full sentence, any other braces stay literal, and `""` hides the links.
- `voice` defaults to `"default"` and is passed to the `tts` command for sentence audio. It is trimmed and must not be blank; an empty value returns `422` when a profile is saved.
- Story generation, glossing, and translation checking call an OpenAI-compatible endpoint (`chat_model` names the server-side model; the provider is always `openai`). Endpoints that need AI configuration return `400` with a clear message while the active profile has no `ai_url` or `ai_key`.
- The API key is encrypted at rest in the local SQLite database and is never returned by the API (profiles only report whether a key is set). Encryption uses a Fernet key in a sibling file named after the database (`<db_stem>.key`, mode `0600`, so `~/.local/share/tutor/tutor2.key` by default); keep both the database and the key file private and never share or commit them.

| Setting       | Default                                                                | Description                                                                                                                                                                     |
| ------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `target_lang` | `es`                                                                   | Language code of the stories you are learning (e.g. `es`, `de`). Sent to the model as its full language name.                                                                   |
| `native_lang` | `en`                                                                   | Your native language code; word glosses, translation feedback, and corrections are produced in this language.                                                                   |
| `direction`   | `ltr`                                                                  | Text direction applied to the story title and reader. Must be `ltr` or `rtl`; any other value is rejected.                                                                      |
| `level`       | `intermediate`                                                         | Story difficulty. Must be one of `beginner`, `intermediate`, `advanced`, `proficient`, `fluent`; any other value is rejected.                                                   |
| `lookup_url`  | `https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}` | Inspector lookup links. The `{word}` placeholder is replaced with the URL-encoded selected word or full sentence; any other braces stay literal. Set to `""` to hide the links. |
| `chat_model`  | `gemma4`                                                               | Server-side model id used for story generation, glossing, and translation checking.                                                                                             |
| `voice`       | `default`                                                              | Voice name passed to `tts` for sentence audio. Trimmed; must not be blank (an empty value is rejected with `422`).                                                              |
| `ai_url`      | empty                                                                  | Base URL of the OpenAI-compatible chat model endpoint.                                                                                                                          |
| `ai_key`      | empty                                                                  | API key sent to the chat model endpoint. Encrypted at rest in the database with a sibling key file and never returned by the API.                                               |
| `llm_timeout` | `300`                                                                  | Per-request timeout in seconds for chat model calls. Must be a positive number; the total retry deadline for chat model calls is twice this value.                              |

## Sentence audio

When a story is generated or uploaded, each sentence is synthesized once with `tts --write <file.ogg> <text> <lang> <voice>` using the active profile's `target_lang` and `voice`. The resulting `.ogg` bytes are stored in the SQLite `audio` table keyed by the sentence id, so audio is not shared across stories. A failed `tts` call is logged and that sentence is skipped without failing the story.

`GET /api/audio/<sentence_id>` serves an existing clip as `audio/ogg` with `Cache-Control: public, max-age=31536000, immutable`. It returns `404` when the audio row is missing, and it never synthesizes audio on demand: if a clip was not generated when the story was created, it stays unavailable. Deleting a story also deletes its audio rows via cascade.

## Development

Run the tests (build the frontend first, as in Setup, so the React shell test exercises the built assets; without a build it checks that `/` returns the intended `404`):

```bash
uv run pytest
```

Run linting and type checking:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright .
```

Frontend checks (after `pnpm -C frontend install`):

```bash
pnpm -C frontend run test
pnpm -C frontend run typecheck
pnpm -C frontend run lint
```

## About the project

This project started as a test of Qwen4-35B-A3B, to evaluate its performance and model specifics on real work. Alongside, it doubles as a showcase for the `plan` and `develop` skills: `plan` turns a request into a single task file in `tasks/`, and `develop` reads that brief, applies it, and records the outcome in the same file.

The initial results were positive enough that I kept pushing, asking for deep and difficult changes to test the limits of the model and the skills. The repository holds a large number of task files, from the package bootstrap and the SQLite foundation, through the LangChain chains, the reader and inspector, and the harder later work: resolving glosses for prefixed words, versioning the gloss cache key, bounding LLM calls and retries, hardening uploads, and cutting the UI over from HTMX to React.

The design changed several times along the way, and the task history preserves that:

- The frontend began as a Textual TUI, then became a FastAPI plus Jinja2/HTMX app, and finally a FastAPI JSON API with a React (Vite plus TypeScript) frontend built into `backend/web/static/react/`.
- Hardening came after the features: request body and upload limits, `409 Conflict` while a generation is running, loopback Host and Origin checks, LLM timeouts and a retry budget, SQLite WAL, and keeping the API key out of the config file and out of the `Settings` repr.

Every feature ships tests: `pytest` for the backend, with mocked model calls so the suite needs no model server and no network, and Vitest with Testing Library for the React components. `ruff check`, `ruff format --check`, and `pyright` in strict mode are required checks for every task, and generated code keeps tab indentation and double quotes.

The app stays local-first: the only outbound traffic is the call to the OpenAI-compatible chat model endpoint you point it at, and stories and glosses are persisted in SQLite under your home directory.

I use it personally on a daily basis as a language learning tool with plans to evolve it organically as my own learning needs grow.

## Future

The items below are just possibilities, not a committed roadmap; nothing here is scheduled or planned yet.

- **Vocabulary export** — download saved words and glosses as CSV or Anki-compatible files.
- **Words improvements** — prioritize due and learning vocabulary, and track right/wrong counts and streaks.
- **Re-voice audio** — regenerate a story's stored audio after changing the `voice` setting.
- **Translation history** — keep past translations and feedback per story with rating.
- **Multi-user support** — support multiple users with per-user settings and authentication.
