import io
import logging
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi import UploadFile
from fastapi.testclient import TestClient

from backend import audio, chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.web.api import (
	MAX_UPLOAD_SIZE_BYTES,
	UPLOAD_EMPTY_ERROR_TEXT,
	UPLOAD_ENCODING_ERROR_TEXT,
	UPLOAD_EXTENSION_ERROR_TEXT,
	UPLOAD_TOO_LARGE_ERROR_TEXT,
	read_uploaded_text,
)
from backend.web.app import create_app
from backend.web.service import (
	DEFAULT_UPLOAD_TITLE,
	MAX_NEW_WORDS,
	build_uploaded_story,
	gloss_story,
	split_sentences,
)


def make_settings(tmp_path: Path) -> Settings:
	return Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="test-key",
	)


def fake_gloss(_settings: Settings, _database: Database, _sentence: str, token: str) -> WordGloss:
	return WordGloss(surface=token, lemma=token.lower(), translation=f"gloss:{token}", pos="noun")


@pytest.fixture(autouse=True)
def _fake_synthesizer(monkeypatch: pytest.MonkeyPatch) -> None:
	def fake_synthesize(text: str, lang: str, voice: str) -> bytes:
		return f"ogg:{lang}:{voice}:{text}".encode()

	monkeypatch.setattr(audio, "synthesize_sentence", fake_synthesize)


def poll_title(client: TestClient, title: str, timeout: float = 5.0) -> dict[str, Any]:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		payload: dict[str, Any] = client.get("/api/story").json()
		story = payload["story"]
		if story is not None and story["title"] == title:
			return payload
		time.sleep(0.01)
	raise AssertionError(f"{title!r} did not appear in /api/story")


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


def test_gloss_story_glosses_repeated_words_once(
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
		("Hola otra vez.", "otra"),
		("Hola otra vez.", "vez."),
	]


def test_gloss_story_reglosses_only_unmatched_tokens(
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


def test_gloss_story_caches_existing_glosses_without_lookup(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)

	def unexpected_lookup(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		raise AssertionError(f"unexpected lookup for {token!r}")

	monkeypatch.setattr(chains, "lookup_gloss", unexpected_lookup)
	gloss = WordGloss(surface="Hola", lemma="hola", translation="hello", pos="interjection")
	world = WordGloss(surface="mundo", lemma="mundo", translation="world", pos="noun")
	story = StoryPayload(
		title="T",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="Hola mundo.", glosses=[gloss, world])],
	)

	gloss_story(settings, story)

	database = Database(Path(settings.db_path))
	try:
		context_hash = chains.gloss_cache_key(settings, "Hola mundo.")
		assert database.get_gloss("es", "en", "Hola", context_hash) == gloss
		stored = database.get_gloss("es", "en", "mundo.", context_hash)
		assert stored is not None
		assert (stored.lemma, stored.translation, stored.pos) == ("mundo", "world", "noun")
	finally:
		database.close()


def test_gloss_story_keeps_cached_glosses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	settings = make_settings(tmp_path)
	context_hash = chains.gloss_cache_key(settings, "Hola mundo.")
	cached_gloss = WordGloss(surface="Hola", lemma="hola", translation="cached", pos="noun")
	database = Database(Path(settings.db_path))
	try:
		database.put_gloss("es", "en", "Hola", context_hash, cached_gloss)
	finally:
		database.close()

	def unexpected_lookup(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		raise AssertionError(f"unexpected lookup for {token!r}")

	monkeypatch.setattr(chains, "lookup_gloss", unexpected_lookup)
	story = StoryPayload(
		title="T",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(
				text="Hola mundo.",
				glosses=[
					WordGloss(surface="Hola", lemma="hola", translation="fresh", pos="noun"),
					WordGloss(surface="mundo", lemma="mundo", translation="world", pos="noun"),
				],
			)
		],
	)

	gloss_story(settings, story)

	database = Database(Path(settings.db_path))
	try:
		assert database.get_gloss("es", "en", "Hola", context_hash) == cached_gloss
		stored = database.get_gloss("es", "en", "mundo.", context_hash)
		assert stored is not None
		assert stored.translation == "world"
	finally:
		database.close()


def make_upload(content: bytes, filename: str = "cuento.txt") -> UploadFile:
	return UploadFile(file=io.BytesIO(content), filename=filename)


def test_read_uploaded_text_rejects_wrong_extension() -> None:
	text, error = read_uploaded_text(make_upload(b"Hello there.", "story.md"))

	assert text is None
	assert error == UPLOAD_EXTENSION_ERROR_TEXT


def test_read_uploaded_text_rejects_invalid_utf8() -> None:
	text, error = read_uploaded_text(make_upload(b"\xff\xfe\xfa"))

	assert text is None
	assert error == UPLOAD_ENCODING_ERROR_TEXT


@pytest.mark.parametrize("content", [b"", b"   \n\t "])
def test_read_uploaded_text_rejects_empty_file(content: bytes) -> None:
	text, error = read_uploaded_text(make_upload(content))

	assert text is None
	assert error == UPLOAD_EMPTY_ERROR_TEXT


def test_upload_over_size_limit_returns_413(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)
	with TestClient(create_app(settings)) as client:
		response = client.post(
			"/api/story/upload",
			files={"story_file": ("grande.txt", b"a" * (MAX_UPLOAD_SIZE_BYTES + 1), "text/plain")},
		)

	assert response.status_code == 413
	assert response.json()["detail"] == UPLOAD_TOO_LARGE_ERROR_TEXT


def test_upload_with_bom_yields_clean_first_word(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	monkeypatch.setattr(chains, "lookup_gloss", fake_gloss)
	with TestClient(create_app(settings)) as client:
		response = client.post(
			"/api/story/upload",
			files={"story_file": ("bom.txt", b"\xef\xbb\xbfHola mundo.", "text/plain")},
		)
		assert response.status_code == 200
		payload = poll_title(client, "bom")

	first_sentence = payload["story"]["sentences"][0]
	assert first_sentence["text"] == "Hola mundo."
	assert first_sentence["tokens"][0] == "Hola"


def test_upload_over_word_cap_returns_413(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	settings = make_settings(tmp_path)
	gloss_calls: list[str] = []

	def counting_gloss(
		_settings: Settings, _database: Database, _sentence: str, token: str
	) -> WordGloss:
		gloss_calls.append(token)
		return WordGloss(surface=token, lemma=token, translation="x", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", counting_gloss)
	text = " ".join(f"palabra{index}" for index in range(MAX_NEW_WORDS + 1))
	with TestClient(create_app(settings)) as client:
		response = client.post(
			"/api/story/upload",
			files={"story_file": ("grande.txt", text.encode(), "text/plain")},
		)

	assert response.status_code == 413
	assert "limit" in response.json()["detail"]
	assert gloss_calls == []


def test_uploaded_story_stores_audio_for_every_sentence(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = make_settings(tmp_path)
	calls: list[tuple[str, str, str]] = []

	def fake_synthesize(text: str, lang: str, voice: str) -> bytes:
		calls.append((text, lang, voice))
		return f"audio:{text}".encode()

	monkeypatch.setattr(audio, "synthesize_sentence", fake_synthesize)
	monkeypatch.setattr(chains, "lookup_gloss", fake_gloss)
	with TestClient(create_app(settings)) as client:
		client.post(
			"/api/story/upload",
			files={"story_file": ("dos.txt", b"Hola mundo. Adios amigo!", "text/plain")},
		)
		poll_title(client, "dos")

	database = Database(Path(settings.db_path))
	try:
		story_id = database.list_stories()[0].id
		assert database.get_audio(story_id, 0) == b"audio:Hola mundo."
		assert database.get_audio(story_id, 1) == b"audio:Adios amigo!"
	finally:
		database.close()
	assert calls == [
		("Hola mundo.", "es", "default"),
		("Adios amigo!", "es", "default"),
	]


def test_upload_audio_failure_is_logged_and_skipped_without_failing_the_story(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
	caplog: pytest.LogCaptureFixture,
) -> None:
	settings = make_settings(tmp_path)

	def flaky_synthesize(text: str, _lang: str, _voice: str) -> bytes | None:
		if text == "Hola mundo.":
			return None
		return b"audio:ok"

	monkeypatch.setattr(audio, "synthesize_sentence", flaky_synthesize)
	monkeypatch.setattr(chains, "lookup_gloss", fake_gloss)
	with caplog.at_level(logging.ERROR, logger="backend.web.service"):
		with TestClient(create_app(settings)) as client:
			client.post(
				"/api/story/upload",
				files={"story_file": ("falta.txt", b"Hola mundo. Adios amigo!", "text/plain")},
			)
			payload = poll_title(client, "falta")

	assert payload["state"] == "ready"
	database = Database(Path(settings.db_path))
	try:
		story_id = database.list_stories()[0].id
		assert database.get_audio(story_id, 0) is None
		assert database.get_audio(story_id, 1) == b"audio:ok"
	finally:
		database.close()
	assert "Sentence audio synthesis failed" in caplog.text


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
		client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", b"Hola mundo.", "text/plain")},
		)
		poll_title(client, "cuento")
		calls.clear()
		response = client.post("/api/select", json={"sentence": 0, "token": 1})

	assert response.status_code == 200
	assert response.json()["gloss"]["translation"] == "gloss:mundo."
	assert calls == []
