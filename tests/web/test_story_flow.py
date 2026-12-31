import threading
import time
from pathlib import Path

import pytest

from backend.config import Settings, SettingsStore
from backend.db import Database
from backend.schemas import (
	SentenceDraft,
	SentencePayload,
	StoryDraft,
	StoryPayload,
	WordDraft,
	WordGloss,
)
from backend.web import service
from backend.web.service import GenerationStatus, StoryGenerator


def _wait_for_finish(generator: StoryGenerator, timeout: float = 2.0) -> GenerationStatus:
	deadline = time.monotonic() + timeout
	while generator.status == "running" and time.monotonic() < deadline:
		time.sleep(0.01)
	return generator.status


def test_story_generator_starts_only_on_explicit_request_and_tracks_statuses(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	started = threading.Event()
	release = threading.Event()
	generate_calls = 0

	def fake_generate(_settings: Settings, _topic: str | None) -> StoryPayload:
		nonlocal generate_calls
		generate_calls += 1
		started.set()
		assert release.wait(2.0)
		return StoryPayload(
			title="Cuento",
			target_lang="es",
			native_lang="en",
			sentences=[SentencePayload(text="Hola.", glosses=[])],
		)

	def fake_gloss(_settings: Settings, story: StoryPayload) -> StoryDraft:
		return StoryDraft(
			title=story.title,
			target_lang=story.target_lang,
			native_lang=story.native_lang,
			sentences=[
				SentenceDraft(
					text="Hola.",
					words=[WordDraft(surface="Hola.", normalized="hola", gloss=None)],
				)
			],
		)

	def fake_audio(_text: str, _lang: str, _voice: str) -> bytes:
		return b"ogg-bytes"

	monkeypatch.setattr(service.chains, "generate_story", fake_generate)
	monkeypatch.setattr(service, "gloss_story", fake_gloss)
	monkeypatch.setattr(service.audio, "synthesize_sentence", fake_audio)
	generator = StoryGenerator(SettingsStore(settings))
	assert generator.status == "idle"
	assert generate_calls == 0

	assert generator.start("un tema") is True
	assert started.wait(2.0)
	assert generator.status == "running"
	assert generator.start("otro tema") is False
	release.set()
	assert _wait_for_finish(generator) == "ready"
	assert generator.status == "ready"
	assert generate_calls == 1
	with Database(Path(settings.db_path)) as database:
		story = database.latest_story("es", "en")
	assert story is not None
	assert story.title == "Cuento"


def test_story_generator_transitions_to_error_and_can_restart(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	attempts = 0

	def fake_generate(_settings: Settings, _topic: str | None) -> StoryPayload:
		nonlocal attempts
		attempts += 1
		if attempts == 1:
			raise RuntimeError("model unavailable")
		return StoryPayload(
			title="Recovered",
			target_lang="es",
			native_lang="en",
			sentences=[],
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
	generator = StoryGenerator(SettingsStore(settings))
	assert generator.start() is True
	assert _wait_for_finish(generator) == "error"
	assert generator.status == "error"
	assert generator.start() is True
	assert _wait_for_finish(generator) == "ready"
	assert attempts == 2


def test_background_glossing_reuses_in_run_cache_for_normalized_tokens(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	lookup_calls: list[tuple[str, str]] = []

	def fake_lookup(
		_settings: Settings,
		_database: Database,
		sentence: str,
		token: str,
	) -> WordGloss:
		lookup_calls.append((sentence, token))
		return WordGloss(
			surface=token,
			lemma="hola",
			translation="hello",
			pos="INTJ",
			pronunciation="OH-lah",
		)

	def fake_audio(_text: str, _lang: str, _voice: str) -> bytes:
		return b"ogg-bytes"

	monkeypatch.setattr(service.chains, "lookup_gloss", fake_lookup)
	monkeypatch.setattr(service.audio, "synthesize_sentence", fake_audio)
	story = StoryPayload(
		title="Saludo",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="Hola, hola.", glosses=[])],
	)
	generator = StoryGenerator(SettingsStore(settings))
	assert generator.start_glossing(story) is True
	assert _wait_for_finish(generator) == "ready"
	assert lookup_calls == [("Hola, hola.", "Hola,")]
	with Database(Path(settings.db_path)) as database:
		saved = database.latest_story("es", "en")
	assert saved is not None
	assert len(saved.sentences) == 1
	words = saved.sentences[0].words
	assert [word.surface for word in words] == ["Hola,", "hola."]
	assert all(word.gloss is not None for word in words)
	assert words[0].gloss is not None
	assert words[0].gloss.pronunciation == "OH-lah"


def test_background_glossing_synthesizes_audio_sequentially_and_skips_failures(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	calls: list[tuple[str, str, str]] = []
	in_flight = 0
	max_in_flight = 0

	def fake_gloss(_settings: Settings, story: StoryPayload) -> StoryDraft:
		return StoryDraft(
			title=story.title,
			target_lang=story.target_lang,
			native_lang=story.native_lang,
			sentences=[SentenceDraft(text=sentence.text, words=[]) for sentence in story.sentences],
		)

	def fake_audio(text: str, lang: str, voice: str) -> bytes | None:
		nonlocal in_flight, max_in_flight
		in_flight += 1
		max_in_flight = max(max_in_flight, in_flight)
		try:
			calls.append((text, lang, voice))
			if text == "Dos.":
				raise RuntimeError("tts failed")
			return f"ogg:{text}".encode()
		finally:
			in_flight -= 1

	monkeypatch.setattr(service, "gloss_story", fake_gloss)
	monkeypatch.setattr(service.audio, "synthesize_sentence", fake_audio)
	story = StoryPayload(
		title="Tres frases",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="Uno.", glosses=[]),
			SentencePayload(text="Dos.", glosses=[]),
			SentencePayload(text="Tres.", glosses=[]),
		],
	)
	generator = StoryGenerator(SettingsStore(settings))
	assert generator.start_glossing(story) is True
	assert _wait_for_finish(generator) == "ready"
	assert calls == [
		("Uno.", "es", "default"),
		("Dos.", "es", "default"),
		("Tres.", "es", "default"),
	]
	assert max_in_flight == 1
	with Database(Path(settings.db_path)) as database:
		saved = database.latest_story("es", "en")
		assert saved is not None
		ids = [sentence.id for sentence in saved.sentences]
		assert len(ids) == 3
		assert database.get_audio(ids[0]) == b"ogg:Uno."
		assert database.get_audio(ids[1]) is None
		assert database.has_audio(ids[1]) is False
		assert database.get_audio(ids[2]) == b"ogg:Tres."
		assert database.get_audio(ids[2]) == b"ogg:Tres."


def test_stored_audio_is_reused_and_replaced(database: Database) -> None:
	draft = StoryDraft(
		title="Audio",
		target_lang="es",
		native_lang="en",
		sentences=[SentenceDraft(text="Hola.", words=[])],
	)
	saved = database.save_story(draft)
	sentence_id = saved.sentence_ids[0]
	database.put_audio(sentence_id, b"ogg-first")
	assert database.get_audio(sentence_id) == b"ogg-first"
	database.put_audio(sentence_id, b"ogg-second")
	assert database.get_audio(sentence_id) == b"ogg-second"
