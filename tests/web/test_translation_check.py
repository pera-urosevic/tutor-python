from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import (
	SentencePayload,
	StoryPayload,
	TranslationCorrection,
	TranslationFeedback,
)
from app.web.app import create_app
from app.web.service import TRANSLATION_EMPTY_TEXT, TRANSLATION_ERROR_TEXT

FEEDBACK = TranslationFeedback(
	verdict="Good attempt.",
	corrections=[
		TranslationCorrection(
			original="The cat sleep.",
			corrected="The cat sleeps.",
			explanation="Third person singular takes -s.",
		)
	],
)


def make_story(title: str = "El gato") -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="El gato duerme.", glosses=[])],
	)


def make_client(tmp_path: Path, stories: list[StoryPayload]) -> TestClient:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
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


def test_story_page_renders_translation_panel(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])
	html = client.get("/").text
	assert 'name="translation"' in html
	assert ">Check</button>" in html
	assert 'id="translation-feedback"' in html
	assert 'hx-post="/translation/check"' in html
	assert f'name="story_id" value="{story_ids(tmp_path)[0]}"' in html


def test_check_translation_renders_feedback(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	client = make_client(tmp_path, [make_story()])
	captured: list[str] = []

	def fake(settings: Settings, story: StoryPayload, translation: str) -> TranslationFeedback:
		captured.append(story.title)
		return FEEDBACK

	monkeypatch.setattr(chains, "check_translation", fake)
	response = client.post("/translation/check", data={"translation": "The cat sleep."})
	assert response.status_code == 200
	assert captured == ["El gato"]
	html = response.text
	assert "Good attempt." in html
	assert "The cat sleep." in html
	assert "The cat sleeps." in html
	assert "Third person singular takes -s." in html
	assert "Corrected translation" not in html


def test_check_translation_uses_requested_story(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	client = make_client(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	oldest_id = story_ids(tmp_path)[1]
	captured: list[str] = []

	def fake(settings: Settings, story: StoryPayload, translation: str) -> TranslationFeedback:
		captured.append(story.title)
		return FEEDBACK

	monkeypatch.setattr(chains, "check_translation", fake)
	client.post("/translation/check", data={"translation": "x", "story_id": oldest_id})
	assert captured == ["Vieja"]


def test_check_translation_rejects_empty_without_model(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	client = make_client(tmp_path, [make_story()])

	def fail(*_args: Any) -> TranslationFeedback:
		raise AssertionError("model must not be called")

	monkeypatch.setattr(chains, "check_translation", fail)
	response = client.post("/translation/check", data={"translation": "   "})
	assert response.status_code == 200
	assert TRANSLATION_EMPTY_TEXT in response.text


def test_check_translation_reports_model_failure(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	client = make_client(tmp_path, [make_story()])

	def fail(*_args: Any) -> TranslationFeedback | None:
		return None

	monkeypatch.setattr(chains, "check_translation", fail)
	response = client.post("/translation/check", data={"translation": "x"})
	assert response.status_code == 200
	assert TRANSLATION_ERROR_TEXT in response.text


def test_app_js_clears_feedback_on_submit(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])
	script = client.get("/static/app.js").text
	assert 'addEventListener("submit"' in script
	assert "translation-feedback" in script


def test_check_translation_unknown_story_returns_404(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])
	response = client.post(
		"/translation/check",
		data={"translation": "x", "story_id": 999},
	)
	assert response.status_code == 404
