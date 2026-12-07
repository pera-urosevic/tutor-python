from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.web.app import create_app
from app.web.service import find_gloss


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


def make_client(tmp_path: Path, story: StoryPayload | None) -> Iterator[TestClient]:
	db_path = tmp_path / "tutor.db"
	database = Database(db_path)
	try:
		if story is not None:
			database.save_story(story)
	finally:
		database.close()
	settings = Settings(db_path=str(db_path))
	with TestClient(create_app(settings)) as test_client:
		yield test_client


@pytest.fixture
def seeded_client(tmp_path: Path) -> Iterator[TestClient]:
	yield from make_client(tmp_path, make_story())


@pytest.fixture
def empty_client(tmp_path: Path) -> Iterator[TestClient]:
	yield from make_client(tmp_path, None)


def test_find_gloss_matches_case_and_punctuation() -> None:
	sentence = make_story().sentences[0]

	gloss = find_gloss(sentence, "ZORRO,")

	assert gloss is not None
	assert gloss.translation == "fox"


def test_selecting_word_with_gloss_returns_gloss(seeded_client: TestClient) -> None:
	response = seeded_client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert "fox" in response.text
	assert "zorro" in response.text
	assert "SOH-rroh" in response.text


def test_selecting_word_without_gloss_looks_up_gloss(
	seeded_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
	generated = WordGloss(surface="mundo", lemma="mundo", translation="world", pos="noun")

	def generated_gloss(
		_settings: Settings, _database: Database, _sentence: str, _token: str
	) -> WordGloss:
		return generated

	monkeypatch.setattr(chains, "lookup_gloss", generated_gloss)

	response = seeded_client.post("/select", data={"sentence": "1", "token": "1"})

	assert response.status_code == 200
	assert "world" in response.text
	assert "fox" not in response.text


def test_selection_returns_highlighted_word_out_of_band(seeded_client: TestClient) -> None:
	response = seeded_client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert 'id="word-0-1"' in response.text
	assert 'class="word selected"' in response.text
	assert 'hx-swap-oob="true"' in response.text


@pytest.mark.parametrize(("sentence", "token"), [(2, 0), (0, 3), (-1, 0)])
def test_out_of_range_indices_return_404(
	seeded_client: TestClient, sentence: int, token: int
) -> None:
	response = seeded_client.post("/select", data={"sentence": str(sentence), "token": str(token)})

	assert response.status_code == 404


def test_selection_without_story_returns_404(empty_client: TestClient) -> None:
	response = empty_client.post("/select", data={"sentence": "0", "token": "0"})

	assert response.status_code == 404


def test_page_renders_htmx_attributes_and_script(seeded_client: TestClient) -> None:
	response = seeded_client.get("/")

	assert response.status_code == 200
	assert 'hx-post="/select"' in response.text
	assert 'hx-target="#inspector"' in response.text
	assert 'hx-vals=\'{"sentence": 0, "token": 1}\'' in response.text
	assert 'id="inspector"' in response.text
	assert 'src="/static/app.js"' in response.text


def test_served_script_contains_keyboard_bindings(client: TestClient) -> None:
	response = client.get("/static/app.js")

	assert response.status_code == 200
	assert "ArrowLeft" in response.text
	assert "ArrowRight" in response.text
	assert "Escape" in response.text
	assert '"/select"' in response.text
	assert "isTextEntry(event.target)" in response.text
	assert 'target.tagName === "INPUT"' in response.text
