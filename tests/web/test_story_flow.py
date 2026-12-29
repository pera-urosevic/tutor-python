import logging
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import audio, chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.web.api import create_api_router
from backend.web.app import create_app
from backend.web.service import StoryGenerator


def make_story(title: str = "El zorro") -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="El zorro corre.", glosses=[])],
	)


def make_settings(tmp_path: Path) -> Settings:
	return Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="test-key",
	)


def seed_story(settings: Settings, story: StoryPayload) -> None:
	database = Database(Path(settings.db_path))
	try:
		database.save_story(story)
	finally:
		database.close()


def poll_title(client: TestClient, title: str, timeout: float = 5.0) -> dict[str, Any]:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		payload: dict[str, Any] = client.get("/api/story").json()
		story = payload["story"]
		if story is not None and story["title"] == title:
			return payload
		time.sleep(0.01)
	raise AssertionError(f"{title!r} did not appear in /api/story")


def poll_state(client: TestClient, state: str, timeout: float = 5.0) -> dict[str, Any]:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		payload: dict[str, Any] = client.get("/api/story").json()
		if payload["state"] == state:
			return payload
		time.sleep(0.01)
	raise AssertionError(f"state {state!r} did not appear in /api/story")


@pytest.fixture(autouse=True)
def _fake_contextual_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
	def fake_lookup(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		return WordGloss(surface=token, lemma=token, translation=f"gloss:{token}", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)


@pytest.fixture(autouse=True)
def _fake_synthesizer(monkeypatch: pytest.MonkeyPatch) -> None:
	def fake_synthesize(text: str, lang: str, voice: str) -> bytes:
		return f"ogg:{lang}:{voice}:{text}".encode()

	monkeypatch.setattr(audio, "synthesize_sentence", fake_synthesize)


def test_existing_story_returns_without_generation(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story())
	calls: list[Settings] = []

	def fake_generate(generation_settings: Settings, topic: str | None = None) -> StoryPayload:
		calls.append(generation_settings)
		return make_story()

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		response = client.get("/api/story")

	assert response.status_code == 200
	assert response.json()["story"]["title"] == "El zorro"
	assert calls == []


def test_finished_generation_is_persisted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	settings = make_settings(tmp_path)

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		return make_story()

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		client.post("/api/story/regenerate", json={})
		payload = poll_title(client, "El zorro")

	assert payload["state"] == "ready"
	database = Database(Path(settings.db_path))
	try:
		stored = database.latest_story()
	finally:
		database.close()
	assert stored is not None
	assert stored.title == "El zorro"


def test_generated_story_is_glossed_before_saving(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	story = StoryPayload(
		title="T",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(
				text="foo bar baz.",
				glosses=[
					WordGloss(surface="foo", lemma="foo", translation="first", pos="noun"),
					WordGloss(surface="bar", lemma="bar", translation="second", pos="noun"),
				],
			)
		],
	)

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		return story

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		client.post("/api/story/regenerate", json={})
		poll_title(client, "T")

	database = Database(Path(settings.db_path))
	try:
		stored = database.latest_story()
	finally:
		database.close()
	assert stored is not None
	assert [gloss.surface for gloss in stored.sentences[0].glosses] == ["foo", "bar", "baz."]
	assert stored.sentences[0].glosses[-1].translation == "gloss:baz."


def test_generated_story_stores_audio_for_every_sentence(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="test-key",
		voice="emma",
	)
	story = StoryPayload(
		title="Dos frases",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="El zorro corre.", glosses=[]),
			SentencePayload(text="Hola mundo.", glosses=[]),
		],
	)
	calls: list[tuple[str, str, str]] = []

	def fake_synthesize(text: str, lang: str, voice: str) -> bytes:
		calls.append((text, lang, voice))
		return f"audio:{text}".encode()

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		return story

	monkeypatch.setattr(audio, "synthesize_sentence", fake_synthesize)
	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		client.post("/api/story/regenerate", json={})
		poll_title(client, "Dos frases")

	database = Database(Path(settings.db_path))
	try:
		story_id = database.list_stories()[0].id
		assert database.get_audio(story_id, 0) == b"audio:El zorro corre."
		assert database.get_audio(story_id, 1) == b"audio:Hola mundo."
	finally:
		database.close()
	assert calls == [
		("El zorro corre.", "es", "emma"),
		("Hola mundo.", "es", "emma"),
	]


def test_audio_failures_are_logged_and_skipped_without_failing_the_story(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
	caplog: pytest.LogCaptureFixture,
) -> None:
	settings = make_settings(tmp_path)
	story = StoryPayload(
		title="Fallos",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="Sin audio.", glosses=[]),
			SentencePayload(text="Excepcion.", glosses=[]),
			SentencePayload(text="Con audio.", glosses=[]),
		],
	)

	def flaky_synthesize(text: str, _lang: str, _voice: str) -> bytes | None:
		if text == "Sin audio.":
			return None
		if text == "Excepcion.":
			raise RuntimeError("tts crashed")
		return b"audio:ok"

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		return story

	monkeypatch.setattr(audio, "synthesize_sentence", flaky_synthesize)
	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with caplog.at_level(logging.ERROR, logger="backend.web.service"):
		with TestClient(create_app(settings)) as client:
			client.post("/api/story/regenerate", json={})
			payload = poll_title(client, "Fallos")

	assert payload["state"] == "ready"
	database = Database(Path(settings.db_path))
	try:
		story_id = database.list_stories()[0].id
		assert database.get_audio(story_id, 0) is None
		assert database.get_audio(story_id, 1) is None
		assert database.get_audio(story_id, 2) == b"audio:ok"
	finally:
		database.close()
	assert caplog.text.count("Sentence audio synthesis failed") == 2


def test_generation_error_reports_error_state(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)

	def failing_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		raise RuntimeError("boom")

	monkeypatch.setattr(chains, "generate_story", failing_generate)
	with TestClient(create_app(settings)) as client:
		client.post("/api/story/regenerate", json={})
		payload = poll_state(client, "error")

	assert payload["story"] is None


def test_save_failure_reports_error_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	settings = make_settings(tmp_path)
	calls: list[Settings] = []

	def fake_generate(generation_settings: Settings, topic: str | None = None) -> StoryPayload:
		calls.append(generation_settings)
		return make_story()

	def failing_save(_database: Database, _story: StoryPayload) -> None:
		raise sqlite3.OperationalError("disk I/O error")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	monkeypatch.setattr(Database, "save_story", failing_save)
	with TestClient(create_app(settings)) as client:
		client.post("/api/story/regenerate", json={})
		payload = poll_state(client, "error")
		client.get("/api/story")

	assert payload["story"] is None
	assert len(calls) == 1


def test_ready_without_story_does_not_restart_generation(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	calls: list[Settings] = []

	def fake_generate(generation_settings: Settings, topic: str | None = None) -> StoryPayload:
		calls.append(generation_settings)
		return make_story()

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	generator = StoryGenerator(settings)
	app = FastAPI()
	app.include_router(create_api_router(settings, generator))
	client = TestClient(app)

	generator.start()
	deadline = time.monotonic() + 5
	while generator.status != "ready" and time.monotonic() < deadline:
		time.sleep(0.01)
	assert generator.status == "ready"
	database = Database(Path(settings.db_path))
	try:
		for summary in database.list_stories():
			database.delete_story(summary.id)
	finally:
		database.close()

	client.get("/api/story")
	client.get("/api/story")

	assert generator.status == "ready"
	assert len(calls) == 1


def test_concurrent_regeneration_calls_generate_once(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story("Viejo"))
	started = threading.Event()
	release = threading.Event()
	calls: list[Settings] = []

	def slow_generate(generation_settings: Settings, topic: str | None = None) -> StoryPayload:
		calls.append(generation_settings)
		started.set()
		assert release.wait(timeout=5)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", slow_generate)
	with TestClient(create_app(settings)) as client:
		first = client.post("/api/story/regenerate", json={})
		assert first.json()["state"] == "generating"
		assert started.wait(timeout=5)
		second = client.post("/api/story/regenerate", json={})
		assert second.status_code == 409
		assert len(calls) == 1
		release.set()
		poll_title(client, "Nuevo")

	assert len(calls) == 1
