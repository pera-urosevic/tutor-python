# Store audio cache metadata

## Description

Add `get_audio_path(cache_key)` and `put_audio(...)` to `Database` so synthesized audio files are indexed by their content hash and can be reused across sessions.

## Files

- `app/db.py`

## Checklist

- [ ] Add `put_audio(cache_key, path, text, voice, engine)` with `INSERT OR REPLACE`
- [ ] Add `get_audio_path(cache_key)` returning `str | None`
- [ ] Confirm an unknown key returns `None`

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; db = Database(pathlib.Path(tempfile.mkdtemp()) / 't.db'); assert db.get_audio_path('missing') is None; db.put_audio('k', '/tmp/a.wav', 'hola', 'v', 'piper'); assert db.get_audio_path('k') == '/tmp/a.wav'; db.close()"`
- Expect: `exit 0`
- Manual: `none`

## Notes

Do not store audio blobs in SQLite; only the path and metadata. Run the project checks before completion.
