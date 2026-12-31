import threading
import time
from pathlib import Path
from typing import cast

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database, StoryRecord
from backend.schemas import (
	SentenceDraft,
	SentencePayload,
	StoryDraft,
	StoryPayload,
	TranslationFeedback,
	WordDraft,
)
from backend.web import api as api_module
from backend.web import service
from backend.web.api import GENERATION_RUNNING_TEXT, STORY_NOT_FOUND_TEXT
from backend.web.app import create_app
from backend.web.service import StoryGenerator


def _save_story(
	settings: Settings,
	title: str,
	target_lang: str,
	native_lang: str,
) -> int:
	draft = StoryDraft(
		title=title,
		target_lang=target_lang,
		native_lang=native_lang,
		sentences=[
			SentenceDraft(
				text="Hola.",
				words=[WordDraft(surface="Hola.", normalized="hola", gloss=None)],
			)
		],
	)
	with Database(Path(settings.db_path)) as database:
		return database.save_story(draft).id


def _wait_for_finish(generator: StoryGenerator, timeout: float = 2.0) -> None:
	deadline = time.monotonic() + timeout
	while generator.status == "running" and time.monotonic() < deadline:
		time.sleep(0.01)


def test_story_read_returns_only_active_pair_stories(settings: Settings) -> None:
	first = _save_story(settings, "Primero", "es", "en")
	second = _save_story(settings, "Segundo", "es", "en")
	foreign = _save_story(settings, "Ajeno", "fr", "en")
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		latest = client.get("/api/story")
		assert latest.status_code == 200
		payload = cast(dict[str, object], latest.json())
		assert payload["state"] == "ready"
		assert payload["selected_story_id"] == second
		stories = cast(list[dict[str, object]], payload["stories"])
		assert [story["id"] for story in stories] == [second, first]
		assert all(story["id"] != foreign for story in stories)
		story = cast(dict[str, object], payload["story"])
		assert story["title"] == "Segundo"

		selected = client.get(f"/api/story?story_id={first}")
		assert selected.status_code == 200
		selected_payload = cast(dict[str, object], selected.json())
		assert selected_payload["selected_story_id"] == first
		assert cast(dict[str, object], selected_payload["story"])["title"] == "Primero"

		for story_id in (foreign, 9999):
			missing = client.get(f"/api/story?story_id={story_id}")
			assert missing.status_code == 404
			assert missing.json()["detail"] == STORY_NOT_FOUND_TEXT


def test_story_read_is_idle_when_only_foreign_stories_exist(settings: Settings) -> None:
	_save_story(settings, "Ajeno", "fr", "en")
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/api/story")
	assert response.status_code == 200
	payload = cast(dict[str, object], response.json())
	assert payload["state"] == "idle"
	assert payload["story"] is None
	assert payload["selected_story_id"] is None
	assert payload["stories"] == []


def test_translation_lookup_is_restricted_to_active_pair_and_checks_errors(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	active = _save_story(settings, "Activo", "es", "en")
	foreign = _save_story(settings, "Ajeno", "fr", "en")
	calls: list[tuple[int, str]] = []

	def fake_check(
		_settings: Settings,
		story: StoryRecord,
		translation: str,
	) -> TranslationFeedback:
		calls.append((story.id, translation))
		return TranslationFeedback(verdict="Good", corrections=[])

	monkeypatch.setattr(api_module, "check_story_translation", fake_check)
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		foreign_response = client.post(
			"/api/translation/check",
			json={"translation": "Hello.", "story_id": foreign},
		)
		assert foreign_response.status_code == 404
		assert calls == []

		missing_response = client.post(
			"/api/translation/check",
			json={"translation": "Hello.", "story_id": 9999},
		)
		assert missing_response.status_code == 404

		success = client.post(
			"/api/translation/check",
			json={"translation": "  Hello.  ", "story_id": active},
		)
		assert success.status_code == 200
		payload = cast(dict[str, object], success.json())
		feedback = cast(dict[str, object], payload["feedback"])
		assert feedback["verdict"] == "Good"
		assert feedback["corrections"] == []
		assert calls == [(active, "Hello.")]

		latest = client.post("/api/translation/check", json={"translation": "World."})
		assert latest.status_code == 200
		assert calls[-1] == (active, "World.")

		empty = client.post(
			"/api/translation/check",
			json={"translation": "   ", "story_id": active},
		)
		assert empty.status_code == 422
		assert empty.json()["detail"] == "Translation must not be empty."
		assert len(calls) == 2

		too_long = client.post(
			"/api/translation/check",
			json={"translation": "x" * 20_001, "story_id": active},
		)
		assert too_long.status_code == 422


def test_translation_llm_failure_returns_502(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	_save_story(settings, "Activo", "es", "en")

	def fake_check(
		_settings: Settings,
		_story: StoryRecord,
		_translation: str,
	) -> None:
		return None

	monkeypatch.setattr(api_module, "check_story_translation", fake_check)
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.post("/api/translation/check", json={"translation": "Hello."})
	assert response.status_code == 502
	assert response.json()["detail"] == "Translation check failed."


def test_regenerate_returns_409_while_generation_is_running(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	started = threading.Event()
	release = threading.Event()

	def fake_generate(_settings: Settings, _topic: str | None) -> StoryPayload:
		started.set()
		assert release.wait(2.0)
		return StoryPayload(
			title="Generado",
			target_lang=settings.target_lang,
			native_lang=settings.native_lang,
			sentences=[SentencePayload(text="Hola.", glosses=[])],
		)

	def fake_gloss(_settings: Settings, story: StoryPayload) -> StoryDraft:
		return StoryDraft(
			title=story.title,
			target_lang=story.target_lang,
			native_lang=story.native_lang,
			sentences=[],
		)

	monkeypatch.setattr(service.chains, "generate_story", fake_generate)
	monkeypatch.setattr(service, "gloss_story", fake_gloss)
	app = create_app(settings)
	generator = cast(StoryGenerator, app.state.generator)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		first = client.post("/api/story/regenerate", json={"topic": "un tema"})
		assert first.status_code == 200
		assert cast(dict[str, object], first.json())["state"] == "generating"
		assert started.wait(2.0)
		second = client.post("/api/story/regenerate", json={"topic": "otro"})
		assert second.status_code == 409
		assert second.json()["detail"] == GENERATION_RUNNING_TEXT
		release.set()
		_wait_for_finish(generator)
	assert generator.status != "running"
