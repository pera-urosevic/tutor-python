from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentenceDraft, StoryDraft, WordDraft
from backend.web.app import create_app


def _save_sentence_with_audio(settings: Settings, ogg: bytes) -> int:
	draft = StoryDraft(
		title="Audio",
		target_lang=settings.target_lang,
		native_lang=settings.native_lang,
		sentences=[
			SentenceDraft(
				text="Hola.",
				words=[WordDraft(surface="Hola.", normalized="hola", gloss=None)],
			)
		],
	)
	with Database(Path(settings.db_path)) as database:
		saved = database.save_story(draft)
		sentence_id = saved.sentence_ids[0]
		database.put_audio(sentence_id, ogg)
	return sentence_id


def test_audio_endpoint_serves_stored_bytes_with_immutable_cache_header(
	settings: Settings,
) -> None:
	sentence_id = _save_sentence_with_audio(settings, b"OggS-audio")
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get(f"/api/audio/{sentence_id}")
	assert response.status_code == 200
	assert response.content == b"OggS-audio"
	assert response.headers["content-type"] == "audio/ogg"
	assert response.headers["cache-control"] == "public, max-age=31536000, immutable"


def test_audio_endpoint_returns_404_without_creating_audio(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/api/audio/999")
	assert response.status_code == 404
	assert response.json()["detail"] == "Audio not found"
	with Database(Path(settings.db_path)) as database:
		assert database.has_audio(999) is False
