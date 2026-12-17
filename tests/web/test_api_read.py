import threading
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend import chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import (
	SentencePayload,
	StoryPayload,
	TranslationCorrection,
	TranslationFeedback,
	WordGloss,
)
from backend.web.api import story_state
from backend.web.app import create_app
from backend.web.service import (
	LOOKUP_ERROR_TEXT,
	TRANSLATION_EMPTY_TEXT,
	TRANSLATION_ERROR_TEXT,
	StoryGenerator,
)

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


def make_story(title: str = "El zorro") -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(
				text="El zorro corre.",
				glosses=[
					WordGloss(
						surface="El",
						lemma="el",
						translation="the",
						pos="article",
					),
					WordGloss(
						surface="zorro",
						lemma="zorro",
						translation="fox",
						pos="noun",
						pronunciation="SOH-rroh",
					),
				],
			),
			SentencePayload(text="Hola mundo.", glosses=[]),
		],
	)


def make_client(
	tmp_path: Path,
	stories: list[StoryPayload],
	lookup_url: str = "https://translate.google.com/?text={word}",
) -> TestClient:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		lookup_url=lookup_url,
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


def test_get_story_returns_ready_story_with_tokenized_sentences(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])
	ids = story_ids(tmp_path)

	response = client.get("/api/story")

	assert response.status_code == 200
	payload = response.json()
	assert payload["state"] == "ready"
	assert payload["direction"] == "ltr"
	assert payload["target_lang"] == "es"
	assert payload["native_lang"] == "en"
	assert payload["selected_story_id"] == ids[0]
	assert payload["upload_error"] is None
	assert payload["stories"][0]["id"] == ids[0]
	assert payload["stories"][0]["title"] == "El zorro"
	assert payload["stories"][0]["created_at"]
	assert payload["story"]["id"] == ids[0]
	assert payload["story"]["title"] == "El zorro"
	assert payload["story"]["target_lang"] == "es"
	assert payload["story"]["native_lang"] == "en"
	assert payload["story"]["sentences"] == [
		{"index": 0, "text": "El zorro corre.", "tokens": ["El", "zorro", "corre."]},
		{"index": 1, "text": "Hola mundo.", "tokens": ["Hola", "mundo."]},
	]


def test_get_story_by_id_returns_requested_story(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	ids = story_ids(tmp_path)
	oldest_id = ids[1]

	response = client.get("/api/story", params={"story_id": oldest_id})

	assert response.status_code == 200
	payload = response.json()
	assert payload["state"] == "ready"
	assert payload["selected_story_id"] == oldest_id
	assert payload["story"]["id"] == oldest_id
	assert payload["story"]["title"] == "Vieja"
	assert [story["id"] for story in payload["stories"]] == ids


def test_get_story_unknown_id_returns_404(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.get("/api/story", params={"story_id": 999})

	assert response.status_code == 404


def test_get_story_only_lists_stories_in_the_configured_language(tmp_path: Path) -> None:
	foreign = StoryPayload(
		title="Matin pluvieux",
		target_lang="fr",
		native_lang="en",
		sentences=[SentencePayload(text="Matin pluvieux et calme.", glosses=[])],
	)
	client = make_client(tmp_path, [foreign, make_story()])
	ids = story_ids(tmp_path)

	response = client.get("/api/story")

	assert response.status_code == 200
	payload = response.json()
	assert payload["selected_story_id"] == ids[0]
	assert [story["title"] for story in payload["stories"]] == ["El zorro"]
	assert payload["story"]["title"] == "El zorro"


def test_get_story_without_story_is_read_only(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	calls: list[str | None] = []

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		calls.append(topic)
		return StoryPayload(
			title="Generated story", target_lang="es", native_lang="en", sentences=[]
		)

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	client = TestClient(create_app(settings))
	response = client.get("/api/story")

	assert response.status_code == 200
	payload = response.json()
	assert payload["state"] == "idle"
	assert payload["story"] is None
	assert payload["selected_story_id"] is None
	assert payload["stories"] == []
	assert payload["upload_error"] is None
	assert calls == []


def test_story_state_reports_idle_without_story_and_generating_while_running(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	started = threading.Event()
	release = threading.Event()

	def fake_generate(_settings: Settings, topic: str | None = None) -> StoryPayload:
		started.set()
		assert release.wait(timeout=5)
		return StoryPayload(title="Nuevo", target_lang="es", native_lang="en", sentences=[])

	monkeypatch.setattr(chains, "generate_story", fake_generate)
	generator = StoryGenerator(settings)
	try:
		assert story_state(generator, None) == "idle"
		assert generator.start() is True
		assert started.wait(timeout=5)
		assert story_state(generator, None) == "generating"
		assert story_state(generator, make_story()) == "generating"
	finally:
		release.set()


def test_select_gloss_hit_returns_gloss_and_links(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.post("/api/select", json={"sentence": 0, "token": 1})

	assert response.status_code == 200
	payload = response.json()
	assert payload["error"] is None
	assert payload["gloss"]["surface"] == "zorro"
	assert payload["gloss"]["lemma"] == "zorro"
	assert payload["gloss"]["translation"] == "fox"
	assert payload["gloss"]["pos"] == "noun"
	assert payload["gloss"]["pronunciation"] == "SOH-rroh"
	assert payload["word_text"] == "zorro"
	assert payload["sentence_text"] == "El zorro corre."
	assert payload["lookup_link"] == "https://translate.google.com/?text=zorro"
	assert (
		payload["sentence_lookup_link"] == "https://translate.google.com/?text=El%20zorro%20corre."
	)
	assert payload["direction"] == "ltr"


def test_select_uses_requested_story(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	oldest_id = story_ids(tmp_path)[1]

	response = client.post("/api/select", json={"sentence": 0, "token": 1, "story_id": oldest_id})

	assert response.status_code == 200
	assert response.json()["word_text"] == "zorro"


def test_select_miss_returns_error_text(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.post("/api/select", json={"sentence": 1, "token": 1})

	assert response.status_code == 200
	payload = response.json()
	assert payload["gloss"] is None
	assert payload["error"] == LOOKUP_ERROR_TEXT
	assert payload["word_text"] == "mundo."
	assert payload["sentence_text"] == "Hola mundo."
	assert payload["lookup_link"] == "https://translate.google.com/?text=mundo."
	assert payload["direction"] == "ltr"


def test_select_without_lookup_url_returns_no_links(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()], lookup_url="")

	response = client.post("/api/select", json={"sentence": 0, "token": 1})

	assert response.status_code == 200
	payload = response.json()
	assert payload["lookup_link"] is None
	assert payload["sentence_lookup_link"] is None


@pytest.mark.parametrize(("sentence", "token"), [(2, 0), (0, 3), (-1, 0), (0, -1)])
def test_select_out_of_range_indices_return_404(tmp_path: Path, sentence: int, token: int) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.post("/api/select", json={"sentence": sentence, "token": token})

	assert response.status_code == 404


def test_select_without_story_returns_404(tmp_path: Path) -> None:
	client = make_client(tmp_path, [])

	response = client.post("/api/select", json={"sentence": 0, "token": 0})

	assert response.status_code == 404


def test_select_unknown_story_returns_404(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.post("/api/select", json={"sentence": 0, "token": 0, "story_id": 999})

	assert response.status_code == 404


def test_translation_check_empty_returns_error_without_model(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story()])

	def fail(*_args: Any) -> TranslationFeedback:
		raise AssertionError("model must not be called")

	monkeypatch.setattr(chains, "check_translation", fail)
	response = client.post("/api/translation/check", json={"translation": "   "})

	assert response.status_code == 200
	assert response.json() == {"feedback": None, "error": TRANSLATION_EMPTY_TEXT}


def test_translation_check_model_failure_returns_error(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story()])

	def fail(*_args: Any) -> TranslationFeedback | None:
		return None

	monkeypatch.setattr(chains, "check_translation", fail)
	response = client.post("/api/translation/check", json={"translation": "The cat sleep."})

	assert response.status_code == 200
	assert response.json() == {"feedback": None, "error": TRANSLATION_ERROR_TEXT}


def test_translation_check_success_returns_feedback(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story()])
	captured: list[str] = []

	def fake(settings: Settings, story: StoryPayload, translation: str) -> TranslationFeedback:
		captured.append(story.title)
		return FEEDBACK

	monkeypatch.setattr(chains, "check_translation", fake)
	response = client.post("/api/translation/check", json={"translation": "The cat sleep."})

	assert response.status_code == 200
	assert captured == ["El zorro"]
	payload = response.json()
	assert payload["error"] is None
	assert payload["feedback"]["verdict"] == "Good attempt."
	assert payload["feedback"]["corrections"] == [
		{
			"original": "The cat sleep.",
			"corrected": "The cat sleeps.",
			"explanation": "Third person singular takes -s.",
		}
	]


def test_translation_check_uses_requested_story(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	client = make_client(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	oldest_id = story_ids(tmp_path)[1]
	captured: list[str] = []

	def fake(settings: Settings, story: StoryPayload, translation: str) -> TranslationFeedback:
		captured.append(story.title)
		return FEEDBACK

	monkeypatch.setattr(chains, "check_translation", fake)
	response = client.post(
		"/api/translation/check", json={"translation": "x", "story_id": oldest_id}
	)

	assert response.status_code == 200
	assert captured == ["Vieja"]


def test_translation_check_missing_story_returns_404(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.post("/api/translation/check", json={"translation": "x", "story_id": 999})

	assert response.status_code == 404


def test_translation_check_without_story_returns_404(tmp_path: Path) -> None:
	client = make_client(tmp_path, [])

	response = client.post("/api/translation/check", json={"translation": "x"})

	assert response.status_code == 404


def test_mutation_rejects_foreign_origin(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.post(
		"/api/translation/check",
		json={"translation": "   "},
		headers={"origin": "http://evil.test"},
	)

	assert response.status_code == 403
	assert response.json()["detail"] == "Untrusted request origin"


def test_mutation_allows_loopback_origin(tmp_path: Path) -> None:
	client = make_client(tmp_path, [make_story()])

	response = client.post(
		"/api/translation/check",
		json={"translation": "   "},
		headers={"origin": "http://localhost:5173"},
	)

	assert response.status_code == 200
	assert response.json()["error"] == TRANSLATION_EMPTY_TEXT
