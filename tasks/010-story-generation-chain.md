# Add story generation chain [DONE]

## Description

Add `generate_story(settings, topic=None)` to `app/chains.py`: build a prompt for a short story in the target language with per-sentence glosses in the native language, bind `with_structured_output(StoryPayload)`, and return the validated payload.

## Files

- `app/chains.py`
- `tests/test_chains.py`

## Checklist

- [x] Write a prompt requesting a short story plus one `WordGloss` per word, using `target_lang` and `native_lang`
- [x] Compose `prompt | build_chat_model(settings).with_structured_output(StoryPayload)`
- [x] Invoke the chain and return the parsed `StoryPayload`
- [x] Unit tests in `tests/test_chains.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `none`
- Expect: `manual`
- Manual: With a local OpenAI-compatible server running and `OPENAI_BASE_URL`/`OPENAI_API_KEY` set, call `generate_story(load_config())` and confirm it returns a title and non-empty sentences.

## Tests

- File: `tests/test_chains.py`
- Command: `uv run pytest tests/test_chains.py`
- Cases:
  - the rendered prompt includes the target language, native language, and topic
  - structured output is bound to `StoryPayload`
  - the validated `StoryPayload` is returned
  - a dict result is validated into `StoryPayload`
  - model exceptions propagate (the UI handles them later)

## Notes

Requires tasks 002, 003, and 009. Let exceptions bubble up; the UI handles them in a later task. Run the project checks before completion.

- Items 1-3: added `STORY_PROMPT` (`ChatPromptTemplate`, story in `{target_lang}`, per-word glosses in `{native_lang}`, optional `{topic}`) and `generate_story(settings, topic=None)` in `app/chains.py`, composing `STORY_PROMPT | build_chat_model(settings).with_structured_output(StoryPayload)`, invoking it, and returning `StoryPayload.model_validate(result)`. Checks: `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` → all pass (0 errors, 0 warnings). Manual: `TUTOR_CHAT_MODEL=openai:Gemma4 uv run python -c '... generate_story(load_config(), topic="a cat at the market") ...'` against the local server → title `Milo en el Mercado`, `es`/`en`, 6 sentences with glosses. Note: the default `chat_model` (`openai:gemma4`) is rejected by the local llama-swap server (`no router for requested model`); the server exposes `Gemma4`, so the env override was used for verification.
