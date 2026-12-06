# Add contextual gloss fallback

## Description

Add `lookup_gloss(settings, db, sentence, token)` to `app/chains.py`: return a cached gloss when present, otherwise ask the model with the full sentence context, retry once on failure, cache the result, and return `None` if both attempts fail.

## Files

- `app/chains.py`

## Checklist

- [ ] Compute `context_hash` from the sentence text
- [ ] Return the cached gloss on a database hit
- [ ] On a miss, run `prompt | build_chat_model(settings).with_structured_output(WordGloss)` with one retry
- [ ] Cache and return the gloss, or return `None` after the second failure

## Verification

- Command: `none`
- Expect: `manual`
- Manual: With a local model running, look up an unmapped inflection twice and confirm the second call is served from SQLite.

## Notes

Requires tasks 007 and 009. Do not let a model error escape to the UI from here. Run the project checks before completion.
