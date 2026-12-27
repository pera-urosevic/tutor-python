from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.text import normalize
from backend.web.api import WORDS_NO_STORY_TEXT, WORDS_NOT_ENOUGH_GLOSSES_TEXT
from backend.web.app import create_app


def reverse_items(items: list[str]) -> None:
	items.reverse()


def keep_items(items: list[str]) -> None:
	_ = items


def make_story(
	title: str, texts: list[str], target_lang: str = "es", native_lang: str = "en"
) -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang=target_lang,
		native_lang=native_lang,
		sentences=[SentencePayload(text=text, glosses=[]) for text in texts],
	)


def make_client(
	tmp_path: Path,
	stories: list[StoryPayload],
	gloss_tokens: list[str],
	direction: str = "ltr",
) -> tuple[TestClient, list[int]]:
	settings = Settings(db_path=str(tmp_path / "tutor.db"), direction=direction)
	database = Database(Path(settings.db_path))
	try:
		for story in stories:
			database.save_story(story)
		for token in gloss_tokens:
			database.put_gloss(
				"es",
				"en",
				token,
				"ctx",
				WordGloss(surface=token, lemma=token, translation="x", pos="NOUN"),
			)
		story_ids = [summary.id for summary in database.list_stories()]
	finally:
		database.close()
	return TestClient(create_app(settings)), story_ids


def test_round_returns_sentence_and_six_shuffled_options(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr("backend.web.api.random.shuffle", reverse_items)
	gloss_tokens = ["perro", "gato", "casa", "mesa", "silla", "libro"]
	client, story_ids = make_client(
		tmp_path,
		[make_story("El zorro", ["El zorro corre.", "Hola mundo."])],
		gloss_tokens,
	)

	response = client.get("/api/words/round")

	assert response.status_code == 200
	payload = response.json()
	assert payload["story_id"] == story_ids[0]
	assert payload["story_title"] == "El zorro"
	assert payload["direction"] == "ltr"
	assert " ".join(payload["sentence_tokens"]) in {"El zorro corre.", "Hola mundo."}
	assert 0 <= payload["goal_index"] < len(payload["sentence_tokens"])
	assert payload["answer"] == payload["sentence_tokens"][payload["goal_index"]]
	assert normalize(payload["answer"])
	assert len(payload["options"]) == 6
	assert len(set(payload["options"])) == 6
	assert payload["options"][-1] == payload["answer"]
	assert set(payload["options"][:-1]) <= set(gloss_tokens)


def test_round_uses_configured_direction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr("backend.web.api.random.shuffle", keep_items)
	client, _ = make_client(
		tmp_path,
		[make_story("El zorro", ["El zorro corre."])],
		["perro", "gato", "casa", "mesa", "silla"],
		direction="rtl",
	)

	response = client.get("/api/words/round")

	assert response.status_code == 200
	assert response.json()["direction"] == "rtl"


def test_round_skips_punctuation_only_stories_and_sentences(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr("backend.web.api.random.shuffle", keep_items)
	client, _ = make_client(
		tmp_path,
		[
			make_story("Punctuation", ["...", "!?"]),
			make_story("Playable", ["...", "El zorro corre."]),
		],
		["perro", "gato", "casa", "mesa", "silla"],
	)

	response = client.get("/api/words/round")

	assert response.status_code == 200
	payload = response.json()
	assert payload["story_title"] == "Playable"
	assert payload["sentence_tokens"] == ["El", "zorro", "corre."]
	assert normalize(payload["answer"])


def test_round_returns_404_when_no_story_exists(tmp_path: Path) -> None:
	client, _ = make_client(tmp_path, [], [])

	response = client.get("/api/words/round")

	assert response.status_code == 404
	assert response.json()["detail"] == WORDS_NO_STORY_TEXT


def test_round_returns_404_when_no_story_has_a_playable_word(tmp_path: Path) -> None:
	client, _ = make_client(tmp_path, [make_story("Punctuation", ["...", "!?"])], [])

	response = client.get("/api/words/round")

	assert response.status_code == 404
	assert response.json()["detail"] == WORDS_NO_STORY_TEXT


def test_round_ignores_stories_in_another_language(tmp_path: Path) -> None:
	client, _ = make_client(
		tmp_path,
		[
			make_story(
				"Matin pluvieux", ["Matin pluvieux et calme."], target_lang="fr", native_lang="en"
			)
		],
		["perro", "gato", "casa", "mesa", "silla"],
	)

	response = client.get("/api/words/round")

	assert response.status_code == 404
	assert response.json()["detail"] == WORDS_NO_STORY_TEXT


def test_round_uses_only_stories_in_the_configured_language(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr("backend.web.api.random.shuffle", keep_items)
	client, _ = make_client(
		tmp_path,
		[
			make_story(
				"Matin pluvieux", ["Matin pluvieux et calme."], target_lang="fr", native_lang="en"
			),
			make_story("El zorro", ["El zorro corre."]),
		],
		["perro", "gato", "casa", "mesa", "silla"],
	)

	response = client.get("/api/words/round")

	assert response.status_code == 200
	payload = response.json()
	assert payload["story_title"] == "El zorro"
	assert payload["sentence_tokens"] == ["El", "zorro", "corre."]


def test_round_returns_409_when_fewer_than_five_distractors_exist(tmp_path: Path) -> None:
	client, _ = make_client(
		tmp_path,
		[make_story("El zorro", ["El zorro corre."])],
		["perro", "gato", "casa", "mesa"],
	)

	response = client.get("/api/words/round")

	assert response.status_code == 409
	assert response.json()["detail"] == WORDS_NOT_ENOUGH_GLOSSES_TEXT


def make_glossed_story(title: str, text: str, glosses: list[WordGloss]) -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text=text, glosses=glosses)],
	)


def test_round_returns_the_answer_payload_gloss_and_lookup_link(tmp_path: Path) -> None:
	gloss = WordGloss(
		surface="zorro",
		lemma="zorro",
		translation="fox",
		pos="NOUN",
		pronunciation="ˈθor.ro",
	)
	client, _ = make_client(
		tmp_path,
		[make_glossed_story("El zorro", "Zorro.", [gloss])],
		["perro", "gato", "casa", "mesa", "silla"],
	)

	response = client.get("/api/words/round")

	assert response.status_code == 200
	payload = response.json()
	assert payload["answer"] == "Zorro."
	assert payload["gloss"] == gloss.model_dump()
	assert payload["lookup_link"].endswith(quote(payload["answer"]))


def test_round_returns_null_gloss_when_the_answer_has_no_payload_gloss(tmp_path: Path) -> None:
	client, _ = make_client(
		tmp_path,
		[make_story("El zorro", ["Zorro."])],
		["perro", "gato", "casa", "mesa", "silla"],
	)

	response = client.get("/api/words/round")

	assert response.status_code == 200
	payload = response.json()
	assert payload["answer"] == "Zorro."
	assert payload["gloss"] is None
	assert payload["lookup_link"].endswith(quote(payload["answer"]))
