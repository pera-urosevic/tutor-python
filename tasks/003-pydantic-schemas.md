# Add Pydantic schemas

## Description

Add `app/schemas.py` with the `WordGloss`, `SentencePayload`, and `StoryPayload` models from PLAN.md, plus a `normalized_surface` helper on `WordGloss` used to match LLM glosses against the reader's own tokenizer.

## Files

- `app/schemas.py`

## Checklist

- [ ] Define `WordGloss` with `surface`, `lemma`, `translation`, `pos`, and optional `pronunciation`
- [ ] Define `SentencePayload` with `text` and `glosses`
- [ ] Define `StoryPayload` with `title`, `target_lang`, `native_lang`, and `sentences`
- [ ] Add `WordGloss.normalized_surface` returning the lowercased, punctuation-stripped surface
- [ ] Validate a sample payload

## Verification

- Command: `python3 -c "from app.schemas import StoryPayload; s = StoryPayload(title='t', target_lang='es', native_lang='en', sentences=[{'text': 'Hola, mundo.', 'glosses': [{'surface': 'Hola,', 'lemma': 'hola', 'translation': 'hello', 'pos': 'INTJ'}]}]); assert s.sentences[0].glosses[0].normalized_surface == 'hola'"`
- Expect: `exit 0`
- Manual: `none`

## Notes

Keep the field names exactly as in PLAN.md. Do not add tokenizer logic here beyond `normalized_surface`. Run the project checks before completion.
