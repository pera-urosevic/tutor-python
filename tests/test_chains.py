import logging
import time
from collections.abc import Callable
from typing import Any
from unittest.mock import MagicMock

import pytest
from langchain_core.runnables import RunnableLambda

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


def _story(title: str = "El gato") -> StoryPayload:
	return StoryPayload(title=title, target_lang="es", native_lang="en", sentences=[])


def _gloss() -> WordGloss:
	return WordGloss(surface="corre", lemma="correr", translation="runs", pos="VERB")


def _translation_feedback() -> TranslationFeedback:
	return TranslationFeedback(
		verdict="Close.",
		corrections=[
			TranslationCorrection(
				original="The cat sleep.",
				corrected="The cat sleeps.",
				explanation="Third person singular takes -s.",
			)
		],
	)


def _translation_story(text: str = "El gato duerme.") -> StoryPayload:
	return StoryPayload(
		title="El gato",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text=text, glosses=[])],
	)


def _context_hash(sentence: str, settings: Settings | None = None) -> str:
	return chains.gloss_cache_key(settings if settings is not None else Settings(), sentence)


class _StatusError(RuntimeError):
	def __init__(self, status_code: int) -> None:
		super().__init__(f"status {status_code}")
		self.status_code = status_code


def _stub_chat_model(monkeypatch: pytest.MonkeyPatch, respond: Callable[[Any], Any]) -> None:
	model = MagicMock()
	model.with_structured_output.return_value = RunnableLambda(respond)
	monkeypatch.setattr(chains, "build_chat_model", MagicMock(return_value=model))


@pytest.fixture(autouse=True)
def _no_retry_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(chains, "RETRY_BACKOFF_SECONDS", 0.0)


def test_language_name_resolves_known_code() -> None:
	assert chains.language_name("es") == "Spanish"


def test_language_name_falls_back_to_code_when_invalid() -> None:
	assert chains.language_name("not a code") == "not a code"


def test_build_chat_model_passes_model_base_url_and_api_key(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	init = MagicMock()
	monkeypatch.setattr(chains, "init_chat_model", init)
	settings = Settings(chat_model="test", ai_url="http://127.0.0.1:9/v1", ai_key="secret")
	result = chains.build_chat_model(settings)
	init.assert_called_once_with(
		"test",
		model_provider="openai",
		base_url="http://127.0.0.1:9/v1",
		api_key="secret",
		timeout=settings.llm_timeout,
		max_retries=chains.LLM_MAX_RETRIES,
	)
	assert result is init.return_value


def test_build_chat_model_rebuilds_when_timeout_changes(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	init = MagicMock()
	monkeypatch.setattr(chains, "init_chat_model", init)
	chains.build_chat_model(
		Settings(
			chat_model="timeout-test",
			ai_url="http://127.0.0.1:9/v1",
			ai_key="secret",
			llm_timeout=10.0,
		)
	)
	chains.build_chat_model(
		Settings(
			chat_model="timeout-test",
			ai_url="http://127.0.0.1:9/v1",
			ai_key="secret",
			llm_timeout=20.0,
		)
	)
	assert init.call_count == 2
	assert [call.kwargs["timeout"] for call in init.call_args_list] == [10.0, 20.0]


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


def test_lookup_gloss_different_model_does_not_serve_stale_gloss(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	stale = WordGloss(surface="corre", lemma="viejo", translation="stale", pos="VERB")
	old_key = _context_hash("El niño corre.", Settings(chat_model="otro"))
	db.put_gloss("es", "en", "corre", old_key, stale)
	calls: list[str] = []

	def respond(prompt: Any) -> WordGloss:
		calls.append(str(prompt))
		return _gloss()

	_stub_chat_model(monkeypatch, respond)
	assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") == _gloss()
	assert len(calls) == 1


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


def test_lookup_gloss_stops_retrying_after_deadline(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	calls = 0

	def respond(_prompt: Any) -> WordGloss:
		nonlocal calls
		calls += 1
		time.sleep(0.02)
		raise RuntimeError("slow boom")

	_stub_chat_model(monkeypatch, respond)
	settings = Settings(llm_timeout=0.005)
	assert chains.lookup_gloss(settings, db, "El niño corre.", "corre") is None
	assert calls == 1


def test_check_translation_stops_retrying_after_deadline(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	calls = 0

	def respond(_prompt: Any) -> TranslationFeedback:
		nonlocal calls
		calls += 1
		time.sleep(0.02)
		raise RuntimeError("slow boom")

	_stub_chat_model(monkeypatch, respond)
	settings = Settings(llm_timeout=0.005)
	assert chains.check_translation(settings, _translation_story(), "The cat sleep.") is None
	assert calls == 1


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


def test_check_translation_returns_feedback(monkeypatch: pytest.MonkeyPatch) -> None:
	_stub_chat_model(monkeypatch, lambda _prompt: _translation_feedback())
	result = chains.check_translation(Settings(), _translation_story(), "The cat sleep.")
	assert result == _translation_feedback()


def test_check_translation_prompt_includes_story_translation_and_languages(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	prompts: list[str] = []

	def respond(prompt: Any) -> TranslationFeedback:
		prompts.append(str(prompt))
		return _translation_feedback()

	_stub_chat_model(monkeypatch, respond)
	chains.check_translation(
		Settings(target_lang="de", native_lang="fr"),
		_translation_story("Die Katze schläft."),
		"The cat sleep.",
	)
	assert "Die Katze schläft." in prompts[0]
	assert "The cat sleep." in prompts[0]
	assert "The story is in German" in prompts[0]
	assert "translated it into French" in prompts[0]
	assert "at most one sentence" in prompts[0]


def test_check_translation_returns_none_after_two_failures(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	calls = 0

	def respond(_prompt: Any) -> TranslationFeedback:
		nonlocal calls
		calls += 1
		raise RuntimeError("boom")

	_stub_chat_model(monkeypatch, respond)
	assert chains.check_translation(Settings(), _translation_story(), "The cat sleep.") is None
	assert calls == 2


def test_lookup_gloss_logs_model_failures(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
	caplog: pytest.LogCaptureFixture,
) -> None:
	def respond(_prompt: Any) -> WordGloss:
		raise RuntimeError("boom")

	_stub_chat_model(monkeypatch, respond)
	with caplog.at_level(logging.ERROR, logger="backend.chains"):
		assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") is None
	assert [record.message for record in caplog.records] == [
		"Gloss lookup failed for 'corre'",
		"Gloss lookup failed for 'corre'",
	]
	assert caplog.records[0].exc_info is not None


def test_check_translation_logs_model_failures(
	monkeypatch: pytest.MonkeyPatch,
	caplog: pytest.LogCaptureFixture,
) -> None:
	def respond(_prompt: Any) -> TranslationFeedback:
		raise RuntimeError("boom")

	_stub_chat_model(monkeypatch, respond)
	with caplog.at_level(logging.ERROR, logger="backend.chains"):
		assert chains.check_translation(Settings(), _translation_story(), "The cat sleep.") is None
	assert [record.message for record in caplog.records] == [
		"Translation check failed",
		"Translation check failed",
	]
	assert caplog.records[0].exc_info is not None


def test_lookup_gloss_backs_off_between_retries(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	sleeps: list[float] = []
	monkeypatch.setattr(chains, "RETRY_BACKOFF_SECONDS", 0.25)
	monkeypatch.setattr(time, "sleep", sleeps.append)

	def respond(_prompt: Any) -> WordGloss:
		raise RuntimeError("boom")

	_stub_chat_model(monkeypatch, respond)
	assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") is None
	assert sleeps == [0.25]


def test_lookup_gloss_handles_model_build_failure(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setattr(
		chains, "build_chat_model", MagicMock(side_effect=RuntimeError("bad credentials"))
	)
	assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") is None


@pytest.mark.parametrize(("status_code", "expected_calls"), [(404, 1), (429, 2), (500, 2)])
def test_lookup_gloss_retries_only_transient_status_errors(
	db: Database,
	monkeypatch: pytest.MonkeyPatch,
	status_code: int,
	expected_calls: int,
) -> None:
	calls = 0

	def respond(_prompt: Any) -> WordGloss:
		nonlocal calls
		calls += 1
		raise _StatusError(status_code)

	_stub_chat_model(monkeypatch, respond)
	assert chains.lookup_gloss(Settings(), db, "El niño corre.", "corre") is None
	assert calls == expected_calls


def test_check_translation_handles_model_build_failure(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setattr(
		chains, "build_chat_model", MagicMock(side_effect=RuntimeError("bad credentials"))
	)
	assert chains.check_translation(Settings(), _translation_story(), "The cat sleep.") is None


def test_generate_story_logs_and_reraises_model_build_failure(
	monkeypatch: pytest.MonkeyPatch,
	caplog: pytest.LogCaptureFixture,
) -> None:
	monkeypatch.setattr(
		chains, "build_chat_model", MagicMock(side_effect=RuntimeError("bad credentials"))
	)
	with caplog.at_level(logging.ERROR, logger="backend.chains"):
		with pytest.raises(RuntimeError, match="bad credentials"):
			chains.generate_story(Settings())
	assert caplog.records[0].message == "Story generation failed"
	assert caplog.records[0].exc_info is not None
