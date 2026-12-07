import hashlib
from collections.abc import Callable
from typing import Any
from unittest.mock import MagicMock

import pytest
from langchain_core.runnables import RunnableLambda

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import StoryPayload, WordGloss


def _story(title: str = "El gato") -> StoryPayload:
	return StoryPayload(title=title, target_lang="es", native_lang="en", sentences=[])


def _gloss() -> WordGloss:
	return WordGloss(surface="corre", lemma="correr", translation="runs", pos="VERB")


def _context_hash(sentence: str) -> str:
	return hashlib.sha256(sentence.encode()).hexdigest()


def _stub_chat_model(monkeypatch: pytest.MonkeyPatch, respond: Callable[[Any], Any]) -> None:
	model = MagicMock()
	model.with_structured_output.return_value = RunnableLambda(respond)
	monkeypatch.setattr(chains, "build_chat_model", MagicMock(return_value=model))


def test_language_name_resolves_known_code() -> None:
	assert chains.language_name("es") == "Spanish"


def test_language_name_falls_back_to_code_when_invalid() -> None:
	assert chains.language_name("not a code") == "not a code"


def test_build_chat_model_passes_model_and_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
	init = MagicMock()
	monkeypatch.setattr(chains, "init_chat_model", init)
	settings = Settings(chat_model="test", base_url="http://127.0.0.1:9/v1")
	result = chains.build_chat_model(settings)
	init.assert_called_once_with("test", model_provider="openai", base_url="http://127.0.0.1:9/v1")
	assert result is init.return_value


def test_generate_story_returns_payload(monkeypatch: pytest.MonkeyPatch) -> None:
	_stub_chat_model(monkeypatch, lambda _prompt: _story())
	assert chains.generate_story(Settings()) == _story()


def test_generate_story_prompt_includes_languages_and_topic(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	prompts: list[str] = []

	def respond(prompt: Any) -> StoryPayload:
		prompts.append(str(prompt))
		return _story()

	_stub_chat_model(monkeypatch, respond)
	chains.generate_story(Settings(target_lang="de", native_lang="fr"), topic="a cat")
	assert "Write the story in German." in prompts[0]
	assert "Gloss every word in French." in prompts[0]
	assert "about a cat." in prompts[0]


def test_generate_story_uses_default_topic(monkeypatch: pytest.MonkeyPatch) -> None:
	prompts: list[str] = []

	def respond(prompt: Any) -> StoryPayload:
		prompts.append(str(prompt))
		return _story()

	_stub_chat_model(monkeypatch, respond)
	chains.generate_story(Settings())
	assert "an everyday situation" in prompts[0]


def test_generate_story_prompt_includes_level(monkeypatch: pytest.MonkeyPatch) -> None:
	prompts: list[str] = []

	def respond(prompt: Any) -> StoryPayload:
		prompts.append(str(prompt))
		return _story()

	_stub_chat_model(monkeypatch, respond)
	chains.generate_story(Settings(level="beginner"))
	assert "Aim for a beginner level" in prompts[0]


def test_generate_story_binds_story_schema(monkeypatch: pytest.MonkeyPatch) -> None:
	schemas: list[object] = []
	model = MagicMock()

	def with_structured_output(schema: object) -> RunnableLambda[Any, Any]:
		schemas.append(schema)
		return RunnableLambda(lambda _prompt: _story())

	model.with_structured_output.side_effect = with_structured_output
	monkeypatch.setattr(chains, "build_chat_model", MagicMock(return_value=model))
	chains.generate_story(Settings())
	assert schemas == [StoryPayload]


def test_generate_story_validates_dict_result(monkeypatch: pytest.MonkeyPatch) -> None:
	payload: dict[str, Any] = {
		"title": "T",
		"target_lang": "es",
		"native_lang": "en",
		"sentences": [],
	}
	_stub_chat_model(monkeypatch, lambda _prompt: payload)
	assert chains.generate_story(Settings()) == StoryPayload.model_validate(payload)


def test_generate_story_propagates_model_errors(monkeypatch: pytest.MonkeyPatch) -> None:
	def respond(_prompt: Any) -> StoryPayload:
		raise RuntimeError("model down")

	_stub_chat_model(monkeypatch, respond)
	with pytest.raises(RuntimeError, match="model down"):
		chains.generate_story(Settings())


def test_lookup_gloss_returns_cached_without_model(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	sentence = "El niño corre."
	db.put_gloss("es", "en", "corre", _context_hash(sentence), _gloss())
	monkeypatch.setattr(
		chains,
		"build_chat_model",
		MagicMock(side_effect=AssertionError("model must not be called")),
	)
	assert chains.lookup_gloss(Settings(), db, sentence, "corre") == _gloss()


def test_lookup_gloss_calls_model_with_context_and_caches(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	prompts: list[str] = []

	def respond(prompt: Any) -> WordGloss:
		prompts.append(str(prompt))
		return _gloss()

	_stub_chat_model(monkeypatch, respond)
	result = chains.lookup_gloss(Settings(), db, "El niño corre.", "corre")
	assert result == _gloss()
	assert "El niño corre." in prompts[0]
	assert "corre" in prompts[0]
	assert db.get_gloss("es", "en", "corre", _context_hash("El niño corre.")) is not None


def test_lookup_gloss_prompt_includes_language_names(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	prompts: list[str] = []

	def respond(prompt: Any) -> WordGloss:
		prompts.append(str(prompt))
		return _gloss()

	_stub_chat_model(monkeypatch, respond)
	chains.lookup_gloss(Settings(target_lang="es", native_lang="en"), db, "El niño corre.", "corre")
	assert "The sentence is in Spanish" in prompts[0]
	assert "gloss must be in English" in prompts[0]


def test_lookup_gloss_different_sentence_misses_cache(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	db.put_gloss("es", "en", "corre", _context_hash("Otra frase."), _gloss())
	_stub_chat_model(monkeypatch, lambda _prompt: _gloss())
	assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") == _gloss()


def test_lookup_gloss_retries_once(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	calls = 0

	def respond(_prompt: Any) -> WordGloss:
		nonlocal calls
		calls += 1
		if calls == 1:
			raise RuntimeError("boom")
		return _gloss()

	_stub_chat_model(monkeypatch, respond)
	assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") == _gloss()
	assert calls == 2


def test_lookup_gloss_returns_none_after_two_failures(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	calls = 0

	def respond(_prompt: Any) -> WordGloss:
		nonlocal calls
		calls += 1
		raise RuntimeError("boom")

	_stub_chat_model(monkeypatch, respond)
	assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") is None
	assert calls == 2
	assert db.get_gloss("es", "en", "corre", _context_hash("El niño corre.")) is None
