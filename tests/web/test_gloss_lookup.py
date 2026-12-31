import hashlib

import pytest

from backend import chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import (
	SentenceDraft,
	SentencePayload,
	StoryDraft,
	StoryPayload,
	WordDraft,
	WordGloss,
)
from backend.web.service import gloss_story, resolve_gloss


def _gloss(**overrides: object) -> WordGloss:
	values: dict[str, object] = {
		"surface": "Hola",
		"lemma": "hola",
		"translation": "hello",
		"pos": "INTJ",
	}
	values.update(overrides)
	return WordGloss.model_validate(values)


def test_resolve_gloss_exact_normalized_match_preserves_fields() -> None:
	sentence = SentencePayload(
		text="¡Hola!",
		glosses=[_gloss(surface="¡Hola!", pronunciation="OH-lah")],
	)
	resolved = resolve_gloss(sentence, "HOLA")
	assert resolved is not None
	assert resolved.surface == "¡Hola!"
	assert resolved.lemma == "hola"
	assert resolved.translation == "hello"
	assert resolved.pos == "INTJ"
	assert resolved.pronunciation == "OH-lah"


def test_resolve_gloss_exact_match_wins_over_merged_parts() -> None:
	sentence = SentencePayload(
		text="prefix",
		glosses=[
			_gloss(surface="pre", translation="before", pos="prefix"),
			_gloss(surface="fix", translation="attach", pos="root"),
			_gloss(surface="prefix", translation="whole", pos="noun"),
		],
	)
	resolved = resolve_gloss(sentence, "prefix")
	assert resolved is not None
	assert resolved.translation == "whole"
	assert resolved.pos == "noun"


def test_resolve_gloss_merges_parts_with_stem_fields_and_pronunciation() -> None:
	sentence = SentencePayload(
		text="prefix",
		glosses=[
			_gloss(
				surface="fix",
				lemma="fix",
				translation="attach",
				pos="root",
				pronunciation="fiks",
			),
			_gloss(
				surface="pre",
				lemma="pre",
				translation="before",
				pos="prefix",
				pronunciation="pree",
			),
		],
	)
	resolved = resolve_gloss(sentence, "prefix")
	assert resolved is not None
	assert resolved.surface == "prefix"
	assert resolved.lemma == "fix"
	assert resolved.translation == "before attach"
	assert resolved.pos == "root"
	assert resolved.pronunciation == "fiks"


def test_resolve_gloss_merged_pronunciation_can_be_null() -> None:
	sentence = SentencePayload(
		text="prefix",
		glosses=[
			_gloss(surface="pre", translation="before", pos="prefix", pronunciation="pree"),
			_gloss(surface="fix", translation="attach", pos="root"),
		],
	)
	resolved = resolve_gloss(sentence, "prefix")
	assert resolved is not None
	assert resolved.pronunciation is None


def test_resolve_gloss_requires_contiguous_parts() -> None:
	sentence = SentencePayload(
		text="prefix",
		glosses=[
			_gloss(surface="pre", translation="before", pos="prefix"),
			_gloss(surface="other", translation="other", pos="noun"),
			_gloss(surface="fix", translation="attach", pos="root"),
		],
	)
	assert resolve_gloss(sentence, "prefix") is None


def test_resolve_gloss_returns_none_for_empty_or_unknown_tokens() -> None:
	sentence = SentencePayload(text="Hola.", glosses=[_gloss(surface="Hola")])
	assert resolve_gloss(sentence, "...") is None
	assert resolve_gloss(sentence, "") is None
	assert resolve_gloss(sentence, "mundo") is None


def test_gloss_cache_round_trips_pronunciation_and_null(database: Database) -> None:
	spoken = _gloss(surface="Hola", pronunciation="OH-lah")
	database.put_gloss("es", "en", "Hola", "context-a", spoken)
	stored = database.get_gloss("es", "en", "Hola", "context-a")
	assert stored == spoken
	assert stored is not None
	assert stored.pronunciation == "OH-lah"

	silent = _gloss(surface="mundo", lemma="mundo", translation="world", pos="NOUN")
	database.put_gloss("es", "en", "mundo", "context-a", silent)
	stored_silent = database.get_gloss("es", "en", "mundo", "context-a")
	assert stored_silent == silent
	assert stored_silent is not None
	assert stored_silent.pronunciation is None


def test_gloss_cache_keys_include_context_and_languages(database: Database) -> None:
	gloss = _gloss(surface="Hola")
	database.put_gloss("es", "en", "Hola", "context-a", gloss)
	assert database.get_gloss("es", "en", "Hola", "context-b") is None
	assert database.get_gloss("fr", "en", "Hola", "context-a") is None
	assert database.get_gloss("es", "fr", "Hola", "context-a") is None
	assert database.get_gloss("es", "en", "hola", "context-a") is None


def test_story_words_preserve_gloss_pronunciation_and_null_gloss(database: Database) -> None:
	draft = StoryDraft(
		title="Saludo",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentenceDraft(
				text="Hola mundo.",
				words=[
					WordDraft(
						surface="Hola",
						normalized="hola",
						gloss=_gloss(pronunciation="OH-lah"),
					),
					WordDraft(surface="mundo.", normalized="mundo", gloss=None),
				],
			)
		],
	)
	saved = database.save_story(draft)
	story = database.get_story(saved.id)
	assert story is not None
	assert len(story.sentences) == 1
	words = story.sentences[0].words
	assert len(words) == 2
	assert words[0].gloss is not None
	assert words[0].gloss.pronunciation == "OH-lah"
	assert words[1].gloss is None


def test_gloss_cache_key_is_versioned_by_model_prompt_and_sentence(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	expected = hashlib.sha256(
		f"{settings.chat_model}:{chains.GLOSS_PROMPT_HASH}\nHola.".encode()
	).hexdigest()
	key = chains.gloss_cache_key(settings, "Hola.")
	assert key == expected
	assert len(chains.GLOSS_PROMPT_HASH) == 16
	assert chains.gloss_cache_key(settings, "Adiós.") != key
	assert (
		chains.gloss_cache_key(settings.model_copy(update={"chat_model": "other"}), "Hola.") != key
	)
	monkeypatch.setattr(chains, "GLOSS_PROMPT_HASH", "0" * 16)
	assert chains.gloss_cache_key(settings, "Hola.") != key


def test_lookup_gloss_caches_by_context_hash_and_token(
	database: Database, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	calls: list[str] = []

	def fake_structured(
		_settings: Settings,
		_prompt: object,
		_schema: type[WordGloss],
		inputs: dict[str, object],
		_description: str,
	) -> WordGloss:
		token = str(inputs["token"])
		calls.append(token)
		return WordGloss(
			surface=token,
			lemma="hola",
			translation="hello",
			pos="INTJ",
			pronunciation="OH-lah",
		)

	monkeypatch.setattr(chains, "_structured_call", fake_structured)
	first = chains.lookup_gloss(settings, database, "Hola mundo.", "Hola")
	second = chains.lookup_gloss(settings, database, "Hola mundo.", "Hola")
	assert first == second
	assert first is not None
	assert first.pronunciation == "OH-lah"
	assert calls == ["Hola"]
	other_context = chains.lookup_gloss(settings, database, "Adiós mundo.", "Hola")
	assert other_context is not None
	assert calls == ["Hola", "Hola"]


def test_gloss_story_in_run_cache_uses_context_and_normalized_token(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	calls: list[tuple[str, str]] = []

	def fake_lookup(
		_settings: Settings,
		_database: Database,
		sentence: str,
		token: str,
	) -> WordGloss:
		calls.append((sentence, token))
		return WordGloss(
			surface=token,
			lemma="hola",
			translation="hello",
			pos="INTJ",
			pronunciation="OH-lah",
		)

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)
	story = StoryPayload(
		title="Saludo",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="Hola, hola.", glosses=[])],
	)
	draft = gloss_story(settings, story)
	assert calls == [("Hola, hola.", "Hola,")]
	words = draft.sentences[0].words
	assert [word.surface for word in words] == ["Hola,", "hola."]
	assert all(word.gloss is not None for word in words)


def test_gloss_story_uses_different_context_for_each_sentence(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	calls: list[tuple[str, str]] = []

	def fake_lookup(
		_settings: Settings,
		_database: Database,
		sentence: str,
		token: str,
	) -> WordGloss:
		calls.append((sentence, token))
		return WordGloss(
			surface=token,
			lemma="hola",
			translation="hello",
			pos="INTJ",
		)

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)
	story = StoryPayload(
		title="Saludo",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="Hola.", glosses=[]),
			SentencePayload(text="hola.", glosses=[]),
		],
	)
	gloss_story(settings, story)
	assert calls == [("Hola.", "Hola."), ("hola.", "hola.")]
