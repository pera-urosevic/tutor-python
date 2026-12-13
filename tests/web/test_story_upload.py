import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.text import tokenize
from app.web.app import create_app
from app.web.service import (
	DEFAULT_UPLOAD_TITLE,
	UPLOAD_ERROR_TEXT,
	build_uploaded_story,
	gloss_story,
	split_sentences,
)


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


def latest_story(settings: Settings) -> StoryPayload | None:
	database = Database(Path(settings.db_path))
	try:
		return database.latest_story()
	finally:
		database.close()


def fake_gloss(_settings: Settings, _database: Database, _sentence: str, token: str) -> WordGloss:
	return WordGloss(surface=token, lemma=token.lower(), translation=f"gloss:{token}", pos="noun")


def upload(client: TestClient, filename: str, content: bytes):
	return client.post(
		"/story/upload",
		files={"story_file": (filename, content, "text/plain")},
	)


def poll_story(client: TestClient, expected: str, timeout: float = 5.0) -> str:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		response = client.get("/story")
		if expected in response.text:
			return response.text
		time.sleep(0.01)
	raise AssertionError(f"{expected!r} did not appear in /story")


def test_split_sentences_splits_on_sentence_punctuation() -> None:
	assert split_sentences("Hello there. How are you! Fine? Yes.") == [
		"Hello there.",
		"How are you!",
		"Fine?",
		"Yes.",
	]


def test_split_sentences_drops_empty_parts() -> None:
	assert split_sentences("  One.   Two!\nThree?  ") == ["One.", "Two!", "Three?"]


def test_build_uploaded_story_uses_filename_stem_and_settings(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)

	payload = build_uploaded_story(settings, "mi cuento.txt", "Hola mundo. Adiós!")

	assert payload.title == "mi cuento"
	assert payload.target_lang == settings.target_lang
	assert payload.native_lang == settings.native_lang
	assert [sentence.text for sentence in payload.sentences] == ["Hola mundo.", "Adiós!"]
	assert all(sentence.glosses == [] for sentence in payload.sentences)


def test_build_uploaded_story_falls_back_to_default_title(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)

	payload = build_uploaded_story(settings, "", "Hola.")

	assert payload.title == DEFAULT_UPLOAD_TITLE


def test_gloss_story_glosses_every_word_once_per_sentence(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	calls: list[tuple[str, str]] = []

	def counting_gloss(
		_settings: Settings, _database: Database, sentence: str, token: str
	) -> WordGloss:
		calls.append((sentence, token))
		return WordGloss(surface=token, lemma=token.lower(), translation="x", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", counting_gloss)
	story = StoryPayload(
		title="T",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="Hola hola mundo.", glosses=[]),
			SentencePayload(text="Hola otra vez.", glosses=[]),
		],
	)

	result = gloss_story(settings, story)

	assert [[gloss.surface for gloss in sentence.glosses] for sentence in result.sentences] == [
		["Hola", "mundo."],
		["Hola", "otra", "vez."],
	]
	assert calls == [
		("Hola hola mundo.", "Hola"),
		("Hola hola mundo.", "mundo."),
		("Hola otra vez.", "Hola"),
		("Hola otra vez.", "otra"),
		("Hola otra vez.", "vez."),
	]


def test_gloss_story_relosses_only_unmatched_tokens(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	calls: list[tuple[str, str]] = []

	def counting_gloss(
		_settings: Settings, _database: Database, sentence: str, token: str
	) -> WordGloss:
		calls.append((sentence, token))
		return WordGloss(surface=f"stem:{token}", lemma="x", translation="x", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", counting_gloss)
	story = StoryPayload(
		title="T",
		target_lang="xx",
		native_lang="yy",
		sentences=[
			SentencePayload(
				text="prefix now.",
				glosses=[
					WordGloss(surface="pre", lemma="pre", translation="before", pos="prefix"),
					WordGloss(surface="fix", lemma="fix", translation="attach", pos="root"),
				],
			)
		],
	)

	result = gloss_story(settings, story)

	assert calls == [("prefix now.", "now.")]
	assert [gloss.surface for gloss in result.sentences[0].glosses] == [
		"pre",
		"fix",
		"now.",
	]


def test_index_renders_upload_form(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story())

	with TestClient(create_app(settings)) as client:
		response = client.get("/")

	assert response.status_code == 200
	assert 'type="file"' in response.text
	assert 'name="story_file"' in response.text
	assert 'accept=".txt,text/plain"' in response.text
	assert "Upload story" in response.text
	assert 'hx-post="/story/upload"' in response.text
	assert 'hx-target="#story"' in response.text
	assert 'hx-swap="outerHTML"' in response.text


def test_txt_upload_is_glossed_in_background_and_rendered(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story("Viejo"))
	monkeypatch.setattr(chains, "lookup_gloss", fake_gloss)

	with TestClient(create_app(settings)) as client:
		response = upload(client, "cuento.txt", b"Hola mundo. Adios amigo!")
		assert response.status_code == 200
		assert "Generating story..." in response.text
		body = poll_story(client, ">cuento</h1>")

	assert 'hx-trigger="every 2s"' not in body
	assert ">Hola</span>" in body
	assert ">mundo.</span>" in body
	stored = latest_story(settings)
	assert stored is not None
	assert stored.title == "cuento"
	assert [sentence.text for sentence in stored.sentences] == ["Hola mundo.", "Adios amigo!"]
	for sentence in stored.sentences:
		assert len(sentence.glosses) == len(tokenize(sentence.text))
		assert all(gloss.translation.startswith("gloss:") for gloss in sentence.glosses)


@pytest.mark.parametrize(
	("filename", "content"),
	[
		("story.md", b"Hello there."),
		("empty.txt", b""),
		("blank.txt", b"   \n\t "),
		("invalid.txt", b"\xff\xfe\xfa"),
		("oversized.txt", b"a" * (10 * 1024 + 1)),
	],
)
def test_invalid_upload_renders_error_and_keeps_current_story(
	tmp_path: Path, filename: str, content: bytes
) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, make_story("Viejo"))

	with TestClient(create_app(settings)) as client:
		response = upload(client, filename, content)

	assert response.status_code == 200
	assert UPLOAD_ERROR_TEXT in response.text
	assert "Viejo" in response.text
	assert 'id="story"' in response.text
	stored = latest_story(settings)
	assert stored is not None
	assert stored.title == "Viejo"


def test_selecting_word_in_uploaded_story_needs_no_lazy_lookup(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	calls: list[tuple[str, str]] = []

	def counting_gloss(
		_settings: Settings, _database: Database, sentence: str, token: str
	) -> WordGloss:
		calls.append((sentence, token))
		return fake_gloss(_settings, _database, sentence, token)

	monkeypatch.setattr(chains, "lookup_gloss", counting_gloss)
	with TestClient(create_app(settings)) as client:
		upload(client, "cuento.txt", b"Hola mundo.")
		poll_story(client, ">cuento</h1>")
		calls.clear()
		response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert "gloss:mundo." in response.text
	assert calls == []
