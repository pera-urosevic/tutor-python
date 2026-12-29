from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload
from backend.web.app import create_app

CACHE_CONTROL = "public, max-age=31536000, immutable"


def make_story(title: str = "El zorro") -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="El zorro corre.", glosses=[]),
			SentencePayload(text="Hola mundo.", glosses=[]),
		],
	)


def make_client(tmp_path: Path, stories: list[StoryPayload]) -> tuple[TestClient, list[int]]:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	database = Database(Path(settings.db_path))
	try:
		story_ids = [database.save_story(story) for story in stories]
	finally:
		database.close()
	return TestClient(create_app(settings)), story_ids


def put_audio(tmp_path: Path, story_id: int, sentence: int, ogg: bytes) -> None:
	database = Database(Path(tmp_path / "tutor.db"))
	try:
		database.put_audio(story_id, sentence, ogg)
	finally:
		database.close()


def test_get_audio_returns_ogg_bytes_and_immutable_cache_header(tmp_path: Path) -> None:
	client, [story_id] = make_client(tmp_path, [make_story()])
	put_audio(tmp_path, story_id, 0, b"OggS-fake-audio")

	with client:
		response = client.get("/api/audio", params={"story_id": story_id, "sentence": 0})

	assert response.status_code == 200
	assert response.headers["content-type"] == "audio/ogg"
	assert response.headers["cache-control"] == CACHE_CONTROL
	assert response.content == b"OggS-fake-audio"


def test_get_audio_returns_404_for_missing_story(tmp_path: Path) -> None:
	client, _ = make_client(tmp_path, [make_story()])

	with client:
		response = client.get("/api/audio", params={"story_id": 999, "sentence": 0})

	assert response.status_code == 404


@pytest.mark.parametrize("sentence", [-1, 2])
def test_get_audio_returns_404_for_missing_sentence_index(tmp_path: Path, sentence: int) -> None:
	client, [story_id] = make_client(tmp_path, [make_story()])

	with client:
		response = client.get("/api/audio", params={"story_id": story_id, "sentence": sentence})

	assert response.status_code == 404


def test_get_audio_returns_404_when_audio_row_is_missing(tmp_path: Path) -> None:
	client, [story_id] = make_client(tmp_path, [make_story()])
	put_audio(tmp_path, story_id, 1, b"OggS-second-sentence")

	with client:
		response = client.get("/api/audio", params={"story_id": story_id, "sentence": 0})

	assert response.status_code == 404


def test_get_audio_does_not_share_audio_across_stories(tmp_path: Path) -> None:
	client, [first_id, second_id] = make_client(tmp_path, [make_story("Uno"), make_story("Dos")])
	put_audio(tmp_path, first_id, 0, b"OggS-first-story")

	with client:
		response = client.get("/api/audio", params={"story_id": second_id, "sentence": 0})

	assert response.status_code == 404


def test_get_audio_returns_404_after_story_is_deleted(tmp_path: Path) -> None:
	client, [story_id, _] = make_client(tmp_path, [make_story(), make_story("Otra")])
	put_audio(tmp_path, story_id, 0, b"OggS-fake-audio")

	with client:
		deleted = client.post("/api/story/delete", json={"story_id": story_id})
		response = client.get("/api/audio", params={"story_id": story_id, "sentence": 0})

	assert deleted.status_code == 200
	assert response.status_code == 404


def test_get_audio_requires_story_id_and_sentence(tmp_path: Path) -> None:
	client, [story_id] = make_client(tmp_path, [make_story()])

	with client:
		missing_sentence = client.get("/api/audio", params={"story_id": story_id})
		missing_story = client.get("/api/audio", params={"sentence": 0})

	assert missing_sentence.status_code == 422
	assert missing_story.status_code == 422
