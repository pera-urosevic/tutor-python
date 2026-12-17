import threading
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend import chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.web.api import (
	MAX_REQUEST_BODY_BYTES,
	MAX_TOPIC_LENGTH,
	MAX_TRANSLATION_LENGTH,
	MAX_UPLOAD_SIZE_BYTES,
	REQUEST_TOO_LARGE_TEXT,
	UPLOAD_EMPTY_ERROR_TEXT,
	UPLOAD_ENCODING_ERROR_TEXT,
	UPLOAD_EXTENSION_ERROR_TEXT,
)
from backend.web.app import create_app
from backend.web.service import GENERATION_RUNNING_TEXT, StoryGenerator


def make_story(title: str = "El zorro") -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="El zorro corre.", glosses=[])],
	)


def make_client(tmp_path: Path, stories: list[StoryPayload]) -> TestClient:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="test-key",
	)
	database = Database(Path(settings.db_path))
	try:
		for story in stories:
			database.save_story(story)
	finally:
		database.close()
	return TestClient(create_app(settings))


def story_ids(tmp_path: Path) -> list[int]:
	database = Database(Path(tmp_path / "tutor.db"))
	try:
		return [summary.id for summary in database.list_stories()]
	finally:
		database.close()


def latest_stored_story(tmp_path: Path) -> StoryPayload | None:
	database = Database(Path(tmp_path / "tutor.db"))
	try:
		return database.latest_story()
	finally:
		database.close()


def poll_for_title(client: TestClient, title: str, timeout: float = 5.0) -> dict[str, Any]:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		payload: dict[str, Any] = client.get("/api/story").json()
		story = payload["story"]
		if story is not None and story["title"] == title:
			return payload
		time.sleep(0.01)
	raise AssertionError(f"{title!r} did not appear in /api/story")


def test_regenerate_returns_generating_and_forwards_stripped_topic(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	started = threading.Event()
	release = threading.Event()
	topics: list[str | None] = []

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		topics.append(topic)
		started.set()
		assert release.wait(timeout=5)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	try:
		response = client.post("/api/story/regenerate", json={"topic": "  a brave fox  "})

		assert response.status_code == 200
		payload = response.json()
		assert payload["state"] == "generating"
		assert payload["story"] is None
		assert payload["selected_story_id"] is None
		assert [story["title"] for story in payload["stories"]] == ["Viejo"]
		assert payload["upload_error"] is None
		assert started.wait(timeout=5)
		assert topics == ["a brave fox"]
	finally:
		release.set()
	poll_for_title(client, "Nuevo")


@pytest.mark.parametrize("payload", [{}, {"topic": ""}, {"topic": "   "}, {"topic": None}])
def test_regenerate_empty_or_missing_topic_uses_default(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch, payload: dict[str, object]
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	started = threading.Event()
	release = threading.Event()
	topics: list[str | None] = []

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		topics.append(topic)
		started.set()
		assert release.wait(timeout=5)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	try:
		response = client.post("/api/story/regenerate", json=payload)

		assert response.status_code == 200
		assert response.json()["state"] == "generating"
		assert started.wait(timeout=5)
		assert topics == [None]
	finally:
		release.set()
	poll_for_title(client, "Nuevo")


def test_regenerate_without_body_uses_default(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	started = threading.Event()
	release = threading.Event()
	topics: list[str | None] = []

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		topics.append(topic)
		started.set()
		assert release.wait(timeout=5)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	try:
		response = client.post("/api/story/regenerate")

		assert response.status_code == 200
		assert response.json()["state"] == "generating"
		assert started.wait(timeout=5)
		assert topics == [None]
	finally:
		release.set()
	poll_for_title(client, "Nuevo")


def test_regenerate_rejects_over_long_topic(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])

	response = client.post("/api/story/regenerate", json={"topic": "a" * (MAX_TOPIC_LENGTH + 1)})

	assert response.status_code == 422


def test_translation_check_rejects_over_long_translation(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])

	response = client.post(
		"/api/translation/check",
		json={"translation": "a" * (MAX_TRANSLATION_LENGTH + 1)},
	)

	assert response.status_code == 422


def test_oversized_request_body_is_rejected(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])

	response = client.post("/api/story/regenerate", json={"topic": "a" * MAX_REQUEST_BODY_BYTES})

	assert response.status_code == 413
	assert response.json()["detail"] == REQUEST_TOO_LARGE_TEXT


def test_start_reports_whether_a_generation_was_started(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	started = threading.Event()
	release = threading.Event()

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		started.set()
		assert release.wait(timeout=5)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	generator = StoryGenerator(settings)
	try:
		assert generator.start() is True
		assert started.wait(timeout=5)
		assert generator.start() is False
	finally:
		release.set()


def test_regenerate_returns_conflict_while_generation_running(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	started = threading.Event()
	release = threading.Event()

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		started.set()
		assert release.wait(timeout=5)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	try:
		first = client.post("/api/story/regenerate", json={"topic": "first"})
		assert first.status_code == 200
		assert started.wait(timeout=5)
		second = client.post("/api/story/regenerate", json={"topic": "second"})
		assert second.status_code == 409
		assert second.json()["detail"] == GENERATION_RUNNING_TEXT
	finally:
		release.set()
	poll_for_title(client, "Nuevo")


def test_upload_returns_conflict_while_generation_running(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	started = threading.Event()
	release = threading.Event()

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		started.set()
		assert release.wait(timeout=5)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	try:
		assert client.post("/api/story/regenerate", json={}).status_code == 200
		assert started.wait(timeout=5)
		response = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", b"Hola mundo.", "text/plain")},
		)
		assert response.status_code == 409
		assert response.json()["detail"] == GENERATION_RUNNING_TEXT
	finally:
		release.set()
	poll_for_title(client, "Nuevo")


def test_upload_valid_txt_returns_generating_and_starts_glossing(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	started = threading.Event()
	release = threading.Event()
	gloss_calls: list[str] = []

	def blocking_gloss(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		gloss_calls.append(token)
		started.set()
		assert release.wait(timeout=5)
		return WordGloss(
			surface=token, lemma=token.lower(), translation=f"gloss:{token}", pos="noun"
		)

	monkeypatch.setattr(chains, "lookup_gloss", blocking_gloss)
	try:
		response = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", b"Hola mundo. Adios amigo!", "text/plain")},
		)

		assert response.status_code == 200
		payload = response.json()
		assert payload["state"] == "generating"
		assert payload["story"] is None
		assert payload["selected_story_id"] is None
		assert [story["title"] for story in payload["stories"]] == ["Viejo"]
		assert payload["upload_error"] is None
		assert started.wait(timeout=5)
		assert gloss_calls == ["Hola"]
	finally:
		release.set()
	payload = poll_for_title(client, "cuento")
	assert payload["state"] == "ready"
	assert [sentence["text"] for sentence in payload["story"]["sentences"]] == [
		"Hola mundo.",
		"Adios amigo!",
	]
	stored = latest_stored_story(tmp_path)
	assert stored is not None
	assert all(
		gloss.translation.startswith("gloss:")
		for sentence in stored.sentences
		for gloss in sentence.glosses
	)


def test_upload_exactly_at_size_limit_returns_generating(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	gloss_calls: list[str] = []

	def counting_gloss(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		gloss_calls.append(token)
		return WordGloss(surface=token, lemma=token.lower(), translation="x", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", counting_gloss)
	response = client.post(
		"/api/story/upload",
		files={"story_file": ("limite.txt", b"a" * MAX_UPLOAD_SIZE_BYTES, "text/plain")},
	)

	assert response.status_code == 200
	payload = response.json()
	assert payload["state"] == "generating"
	assert payload["story"] is None
	assert payload["upload_error"] is None
	poll_for_title(client, "limite")
	assert gloss_calls == ["a" * MAX_UPLOAD_SIZE_BYTES]


@pytest.mark.parametrize(
	("filename", "content", "expected_error"),
	[
		("story.md", b"Hello there.", UPLOAD_EXTENSION_ERROR_TEXT),
		("empty.txt", b"", UPLOAD_EMPTY_ERROR_TEXT),
		("blank.txt", b"   \n\t ", UPLOAD_EMPTY_ERROR_TEXT),
		("invalid.txt", b"\xff\xfe\xfa", UPLOAD_ENCODING_ERROR_TEXT),
	],
)
def test_upload_invalid_returns_upload_error_and_keeps_current_story(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
	filename: str,
	content: bytes,
	expected_error: str,
) -> None:
	client = make_client(tmp_path, [make_story("Viejo")])
	seeded_ids = story_ids(tmp_path)
	gloss_calls: list[str] = []

	def counting_gloss(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		gloss_calls.append(token)
		return WordGloss(surface=token, lemma=token.lower(), translation="x", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", counting_gloss)
	response = client.post(
		"/api/story/upload",
		files={"story_file": (filename, content, "text/plain")},
	)

	assert response.status_code == 200
	payload = response.json()
	assert payload["upload_error"] == expected_error
	assert payload["state"] == "ready"
	assert payload["story"]["id"] == seeded_ids[0]
	assert payload["story"]["title"] == "Viejo"
	assert payload["selected_story_id"] == seeded_ids[0]
	assert [story["id"] for story in payload["stories"]] == seeded_ids
	assert gloss_calls == []
	assert story_ids(tmp_path) == seeded_ids


def test_upload_invalid_without_story_returns_upload_error_and_no_story(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [])
	gloss_calls: list[str] = []

	def counting_gloss(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		gloss_calls.append(token)
		return WordGloss(surface=token, lemma=token.lower(), translation="x", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", counting_gloss)
	response = client.post(
		"/api/story/upload",
		files={"story_file": ("story.md", b"Hello there.", "text/plain")},
	)

	assert response.status_code == 200
	payload = response.json()
	assert payload["upload_error"] == UPLOAD_EXTENSION_ERROR_TEXT
	assert payload["state"] == "idle"
	assert payload["story"] is None
	assert payload["selected_story_id"] is None
	assert payload["stories"] == []
	assert gloss_calls == []
	assert story_ids(tmp_path) == []


def test_delete_displayed_story_returns_next_newest(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	ids = story_ids(tmp_path)
	newest_id = ids[0]
	older_id = ids[1]

	response = client.post("/api/story/delete", json={"story_id": newest_id})

	assert response.status_code == 200
	payload = response.json()
	assert payload["state"] == "ready"
	assert payload["story"]["id"] == older_id
	assert payload["story"]["title"] == "Vieja"
	assert payload["selected_story_id"] == older_id
	assert [story["id"] for story in payload["stories"]] == [older_id]
	assert payload["upload_error"] is None
	assert story_ids(tmp_path) == [older_id]


def test_delete_last_story_returns_generating(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Vieja")])
	story_id = story_ids(tmp_path)[0]

	response = client.post("/api/story/delete", json={"story_id": story_id})

	assert response.status_code == 200
	payload = response.json()
	assert payload["state"] == "generating"
	assert payload["story"] is None
	assert payload["selected_story_id"] is None
	assert payload["stories"] == []
	assert payload["upload_error"] is None
	poll_for_title(client, "Generated story")


def test_delete_unknown_story_returns_current_story_without_404(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	ids = story_ids(tmp_path)

	response = client.post("/api/story/delete", json={"story_id": 999})

	assert response.status_code == 200
	payload = response.json()
	assert payload["state"] == "ready"
	assert payload["story"]["id"] == ids[0]
	assert payload["story"]["title"] == "Nueva"
	assert payload["selected_story_id"] == ids[0]
	assert [story["id"] for story in payload["stories"]] == ids
	assert story_ids(tmp_path) == ids
