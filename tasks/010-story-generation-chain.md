# Add story generation chain

## Description

Add `generate_story(settings, topic=None)` to `app/chains.py`: build a prompt for a short story in the target language with per-sentence glosses in the native language, bind `with_structured_output(StoryPayload)`, and return the validated payload.

## Files

- `app/chains.py`

## Checklist

- [ ] Write a prompt requesting a short story plus one `WordGloss` per word, using `target_lang` and `native_lang`
- [ ] Compose `prompt | build_chat_model(settings).with_structured_output(StoryPayload)`
- [ ] Invoke the chain and return the parsed `StoryPayload`

## Verification

- Command: `none`
- Expect: `manual`
- Manual: With a local OpenAI-compatible server running and `OPENAI_BASE_URL`/`OPENAI_API_KEY` set, call `generate_story(load_config())` and confirm it returns a title and non-empty sentences.

## Notes

Requires tasks 002, 003, and 009. Let exceptions bubble up; the UI handles them in a later task. Run the project checks before completion.
