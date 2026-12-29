from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.web.app import create_app
from backend.web.service import find_gloss


def make_story() -> StoryPayload:
	return StoryPayload(
		title="El zorro",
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


def make_prefix_story() -> StoryPayload:
	return StoryPayload(
		title="Prefix story",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(
				text="prefix.",
				glosses=[
					WordGloss(surface="pre", lemma="pre", translation="before", pos="prefix"),
					WordGloss(surface="fix", lemma="fix", translation="attach", pos="root"),
				],
			)
		],
	)


def make_client(tmp_path: Path, story: StoryPayload) -> Iterator[TestClient]:
	db_path = tmp_path / "tutor.db"
	database = Database(db_path)
	try:
		database.save_story(story)
	finally:
		database.close()
	settings = Settings(db_path=str(db_path))
	with TestClient(create_app(settings)) as test_client:
		yield test_client


@pytest.fixture
def prefix_client(tmp_path: Path) -> Iterator[TestClient]:
	yield from make_client(tmp_path, make_prefix_story())


def test_find_gloss_matches_case_and_punctuation() -> None:
	sentence = make_story().sentences[0]

	gloss = find_gloss(sentence, "ZORRO,")

	assert gloss is not None
	assert gloss.translation == "fox"


def test_find_gloss_merges_adjacent_prefix_glosses() -> None:
	sentence = SentencePayload(
		text="prefix.",
		glosses=[
			WordGloss(surface="pre", lemma="pre", translation="before", pos="prefix"),
			WordGloss(surface="fix", lemma="fix", translation="attach", pos="root"),
		],
	)

	gloss = find_gloss(sentence, "prefix")

	assert gloss is not None
	assert gloss.surface == "prefix"
	assert gloss.translation == "before attach"
	assert gloss.lemma == "fix"


def test_find_gloss_prefers_exact_match_over_merge() -> None:
	sentence = SentencePayload(
		text="prefix",
		glosses=[
			WordGloss(surface="prefix", lemma="fix", translation="exact", pos="noun"),
			WordGloss(surface="pre", lemma="pre", translation="before", pos="prefix"),
			WordGloss(surface="fix", lemma="fix", translation="attach", pos="root"),
		],
	)

	gloss = find_gloss(sentence, "prefix")

	assert gloss is not None
	assert gloss.translation == "exact"


def test_find_gloss_does_not_merge_non_adjacent_glosses() -> None:
	sentence = SentencePayload(
		text="prefix",
		glosses=[
			WordGloss(surface="pre", lemma="pre", translation="before", pos="prefix"),
			WordGloss(surface="mid", lemma="mid", translation="middle", pos="root"),
			WordGloss(surface="fix", lemma="fix", translation="attach", pos="root"),
		],
	)

	assert find_gloss(sentence, "prefix") is None


def test_find_gloss_does_not_merge_overshooting_glosses() -> None:
	sentence = SentencePayload(
		text="prefi",
		glosses=[
			WordGloss(surface="pre", lemma="pre", translation="before", pos="prefix"),
			WordGloss(surface="fix", lemma="fix", translation="attach", pos="root"),
		],
	)

	assert find_gloss(sentence, "prefi") is None


def test_find_gloss_returns_none_when_nothing_matches() -> None:
	sentence = make_story().sentences[0]

	assert find_gloss(sentence, "missing") is None


def test_selecting_split_prefix_word_returns_merged_gloss(prefix_client: TestClient) -> None:
	response = prefix_client.post("/api/select", json={"sentence": 0, "token": 0})

	assert response.status_code == 200
	assert response.json()["gloss"]["translation"] == "before attach"


def test_select_sets_audio_url_only_when_the_sentence_has_audio(tmp_path: Path) -> None:
	db_path = tmp_path / "tutor.db"
	database = Database(db_path)
	try:
		story_id = database.save_story(make_story())
		database.put_audio(story_id, 0, b"OggS-audio")
	finally:
		database.close()
	settings = Settings(db_path=str(db_path))

	with TestClient(create_app(settings)) as client:
		with_audio = client.post("/api/select", json={"sentence": 0, "token": 1})
		without_audio = client.post("/api/select", json={"sentence": 1, "token": 0})

	assert with_audio.status_code == 200
	assert with_audio.json()["audio_url"] == f"/api/audio?story_id={story_id}&sentence=0"
	assert without_audio.status_code == 200
	assert without_audio.json()["audio_url"] is None
