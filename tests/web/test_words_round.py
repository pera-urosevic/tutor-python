from pathlib import Path
from typing import cast
from urllib.parse import quote

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentenceDraft, StoryDraft, WordDraft, WordGloss
from backend.web.api import (
	WORDS_NO_STORY_TEXT,
	WORDS_NOT_ENOUGH_GLOSSES_TEXT,
)
from backend.web.app import create_app


def _gloss(surface: str, translation: str) -> WordGloss:
	return WordGloss(
		surface=surface,
		lemma=surface.strip(".,!¡").lower(),
		translation=translation,
		pos="NOUN",
		pronunciation="pron",
	)


def _seed_story(
	settings: Settings,
	title: str,
	target_lang: str,
	native_lang: str,
	sentences: list[SentenceDraft],
) -> int:
	draft = StoryDraft(
		title=title,
		target_lang=target_lang,
		native_lang=native_lang,
		sentences=sentences,
	)
	with Database(Path(settings.db_path)) as database:
		return database.save_story(draft).id


def _put_cache(
	database: Database,
	target_lang: str,
	native_lang: str,
	tokens: list[str],
) -> None:
	for token in tokens:
		database.put_gloss(
			target_lang,
			native_lang,
			token,
			"context",
			_gloss(token, f"translation-{token}"),
		)


def test_words_round_requires_active_pair_playable_glossed_sentence(
	settings: Settings,
) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		empty = client.get("/api/words/round")
	assert empty.status_code == 404
	assert empty.json()["detail"] == WORDS_NO_STORY_TEXT

	_seed_story(
		settings,
		"Ajeno",
		"fr",
		"en",
		[
			SentenceDraft(
				text="Bonjour.",
				words=[
					WordDraft(
						surface="Bonjour.",
						normalized="bonjour",
						gloss=_gloss("Bonjour.", "hello"),
					)
				],
			)
		],
	)
	_seed_story(
		settings,
		"Sin glosa",
		"es",
		"en",
		[
			SentenceDraft(
				text="Hola.",
				words=[WordDraft(surface="Hola.", normalized="hola", gloss=None)],
			)
		],
	)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		unglossed = client.get("/api/words/round")
	assert unglossed.status_code == 404
	assert unglossed.json()["detail"] == WORDS_NO_STORY_TEXT


def test_words_round_requires_five_distractors_excluding_normalized_answer(
	settings: Settings,
) -> None:
	story_id = _seed_story(
		settings,
		"Saludo",
		"es",
		"en",
		[
			SentenceDraft(
				text="Hola.",
				words=[
					WordDraft(
						surface="Hola.",
						normalized="hola",
						gloss=_gloss("Hola.", "hello"),
					)
				],
			)
		],
	)
	with Database(Path(settings.db_path)) as database:
		_put_cache(database, "es", "en", ["hola", "uno", "dos", "tres", "cuatro"])
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/api/words/round")
	assert response.status_code == 409
	assert response.json()["detail"] == WORDS_NOT_ENOUGH_GLOSSES_TEXT
	with Database(Path(settings.db_path)) as database:
		assert database.get_story(story_id) is not None


def test_words_round_returns_six_distinct_options_with_gloss_and_lookup(
	settings: Settings,
) -> None:
	story_id = _seed_story(
		settings,
		"Cuento",
		"es",
		"en",
		[
			SentenceDraft(
				text="Nada.",
				words=[WordDraft(surface="Nada.", normalized="nada", gloss=None)],
			),
			SentenceDraft(
				text="Hola, mundo.",
				words=[
					WordDraft(
						surface="Hola,",
						normalized="hola",
						gloss=_gloss("Hola,", "hello"),
					),
					WordDraft(surface="mundo.", normalized="mundo", gloss=None),
				],
			),
		],
	)
	with Database(Path(settings.db_path)) as database:
		_put_cache(
			database,
			"es",
			"en",
			["hola", "¡Hola!", "uno", "dos", "tres", "cuatro", "cinco"],
		)
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/api/words/round")
	assert response.status_code == 200
	payload = cast(dict[str, object], response.json())
	assert payload["story_id"] == story_id
	assert payload["story_title"] == "Cuento"
	assert payload["direction"] == "ltr"
	assert payload["sentence_tokens"] == ["Hola,", "mundo."]
	assert payload["goal_index"] == 0
	assert payload["answer"] == "Hola,"
	options = cast(list[str], payload["options"])
	assert len(options) == 6
	assert len(set(options)) == 6
	assert set(options) == {"Hola,", "uno", "dos", "tres", "cuatro", "cinco"}
	assert "hola" not in options
	assert "¡Hola!" not in options
	gloss = cast(dict[str, object], payload["gloss"])
	assert gloss["translation"] == "hello"
	assert gloss["pronunciation"] == "pron"
	expected_link = settings.lookup_url.replace("{word}", quote("Hola,", safe=""))
	assert payload["lookup_link"] == expected_link
