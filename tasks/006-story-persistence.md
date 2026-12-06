# Persist stories

## Description

Add `save_story(story)` and `latest_story()` to `Database`, storing `StoryPayload.model_dump_json()` in `stories.payload_json` so a generated story can be reloaded on the next launch.

## Files

- `app/db.py`

## Checklist

- [ ] Add `save_story(story)` inserting title, both languages, the JSON payload, and a UTC timestamp
- [ ] Add `latest_story()` returning the newest row as `StoryPayload | None`
- [ ] Round-trip a sample story through a temporary database

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; from app.schemas import StoryPayload; s = StoryPayload(title='t', target_lang='es', native_lang='en', sentences=[]); db = Database(pathlib.Path(tempfile.mkdtemp()) / 't.db'); db.save_story(s); assert db.latest_story() == s; db.close()"`
- Expect: `exit 0`
- Manual: `none`

## Notes

Deserialize with `StoryPayload.model_validate_json`. Do not change the schema from task 005. Run the project checks before completion.
