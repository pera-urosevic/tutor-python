import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.web.app import create_app

GENERATING_TEXT = "Generating story..."
ERROR_TEXT = "Could not generate a story."


def make_story(title: str = "El zorro") -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="El zorro corre.", glosses=[])],
	)


def make_settings(tmp_path: Path) -> Settings:
	return Settings(db_path=str(tmp_path / "tutor.db"))


def seed_story(settings: Settings, story: StoryPayload) -> None:
	database = Database(Path(settings.db_path))
	try:
		database.save_story(story)
	finally:
		database.close()


def poll_story(client: TestClient, expected: str, timeout: float = 5.0) -> str:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		response = client.get("/story")
		if expected in response.text:
			return response.text
		time.sleep(0.01)
	raise AssertionError(f"{expected!r} did not appear in /story")


@pytest.fixture(autouse=True)
def _fake_contextual_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
	def fake_lookup(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		return WordGloss(surface=token, lemma=token, translation=f"gloss:{token}", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)


def test_existing_story_renders_without_generation(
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
		response = client.get("/")

	assert response.status_code == 200
	assert "El zorro" in response.text
	assert GENERATING_TEXT not in response.text
	assert calls == []


def test_empty_database_starts_generation_and_polls(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	started = threading.Event()

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		started.set()
		return make_story()

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		response = client.get("/")

		assert response.status_code == 200
		assert GENERATING_TEXT in response.text
		assert 'hx-get="/story"' in response.text
		assert 'hx-trigger="every 2s"' in response.text
		assert started.wait(timeout=5)


def test_finished_generation_is_persisted_and_rendered(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		return make_story()

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		client.get("/")
		body = poll_story(client, ">El zorro</h1>")

	assert 'hx-trigger="every 2s"' not in body
	assert "corre." in body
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
		target_lang="xx",
		native_lang="yy",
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
		client.get("/")
		poll_story(client, ">T</h1>")

	database = Database(Path(settings.db_path))
	try:
		stored = database.latest_story()
	finally:
		database.close()
	assert stored is not None
	assert [gloss.surface for gloss in stored.sentences[0].glosses] == ["foo", "bar", "baz."]
	assert stored.sentences[0].glosses[-1].translation == "gloss:baz."


def test_generation_error_renders_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	settings = make_settings(tmp_path)

	def failing_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		raise RuntimeError("boom")

	monkeypatch.setattr(chains, "generate_story", failing_generate)
	with TestClient(create_app(settings)) as client:
		client.get("/")
		body = poll_story(client, ERROR_TEXT)

	assert 'hx-post="/story/regenerate"' in body
	assert "Try again" in body


def test_regenerate_starts_a_new_generation(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story("Viejo"))
	calls: list[Settings] = []

	def fake_generate(generation_settings: Settings, topic: str | None = None) -> StoryPayload:
		calls.append(generation_settings)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		initial = client.get("/")
		assert "Viejo" in initial.text
		response = client.post("/story/regenerate")
		assert response.status_code == 200
		assert GENERATING_TEXT in response.text
		body = poll_story(client, ">Nuevo</h1>")

	assert "Nuevo" in body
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
		first = client.post("/story/regenerate")
		assert GENERATING_TEXT in first.text
		assert started.wait(timeout=5)
		second = client.post("/story/regenerate")
		assert GENERATING_TEXT in second.text
		assert len(calls) == 1
		release.set()
		body = poll_story(client, ">Nuevo</h1>")

	assert "Nuevo" in body
	assert len(calls) == 1


def test_index_renders_topic_input(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story())

	with TestClient(create_app(settings)) as client:
		response = client.get("/")

	assert 'name="topic"' in response.text
	assert 'hx-post="/story/regenerate"' in response.text


def test_regenerate_forwards_topic(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story("Viejo"))
	topics: list[str | None] = []

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		topics.append(topic)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		response = client.post("/story/regenerate", data={"topic": "  a brave fox  "})
		assert response.status_code == 200
		poll_story(client, ">Nuevo</h1>")

	assert topics == ["a brave fox"]


def test_regenerate_empty_topic_uses_default(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story("Viejo"))
	topics: list[str | None] = []

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		topics.append(topic)
		return make_story("Nuevo")

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	with TestClient(create_app(settings)) as client:
		response = client.post("/story/regenerate", data={"topic": "   "})
		assert response.status_code == 200
		poll_story(client, ">Nuevo</h1>")

	assert topics == [None]
