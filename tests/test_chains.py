from collections.abc import Callable

import pytest
from pydantic import BaseModel

from backend import chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import StoryPayload, TranslationFeedback, WordGloss


class _StatusError(Exception):
	def __init__(self, status_code: int) -> None:
		super().__init__(f"status {status_code}")
		self.status_code = status_code


class _StubModel:
	def __init__(self, responses: list[object]) -> None:
		self._responses = responses
		self.calls = 0

	def with_structured_output(self, _schema: type[BaseModel]) -> Callable[[object], object]:
		def invoke(_inputs: object) -> object:
			self.calls += 1
			response = self._responses.pop(0)
			if isinstance(response, Exception):
				raise response
			return response

		return invoke


class _FakeClock:
	def __init__(self, monotonic_values: list[float]) -> None:
		self._monotonic_values = iter(monotonic_values)
		self.sleeps: list[float] = []

	def monotonic(self) -> float:
		return next(self._monotonic_values)

	def sleep(self, seconds: float) -> None:
		self.sleeps.append(seconds)


def _install_stub(
	monkeypatch: pytest.MonkeyPatch,
	responses: list[object],
) -> _StubModel:
	stub = _StubModel(responses)

	def fake_build_model(_settings: Settings) -> _StubModel:
		return stub

	monkeypatch.setattr(chains, "build_chat_model", fake_build_model)
	return stub


def _install_clock(
	monkeypatch: pytest.MonkeyPatch,
	monotonic_values: list[float],
) -> _FakeClock:
	clock = _FakeClock(monotonic_values)
	monkeypatch.setattr(chains, "time", clock)
	return clock


def _story() -> StoryPayload:
	return StoryPayload(
		title="El gato",
		target_lang="es",
		native_lang="en",
		sentences=[],
	)


def test_generate_story_retries_with_backoff_then_succeeds(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	stub = _install_stub(monkeypatch, [RuntimeError("temporary"), _story()])
	clock = _install_clock(monkeypatch, [0.0, 0.0])
	result = chains.generate_story(settings, "un gato")
	assert result.title == "El gato"
	assert stub.calls == 2
	assert clock.sleeps == [chains.RETRY_BACKOFF_SECONDS]


def test_generate_story_raises_after_two_failed_attempts(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	stub = _install_stub(
		monkeypatch,
		[RuntimeError("first"), RuntimeError("second")],
	)
	clock = _install_clock(monkeypatch, [0.0, 0.0, 0.0])
	with pytest.raises(RuntimeError, match="Story generation failed"):
		chains.generate_story(settings)
	assert stub.calls == chains.MAX_ATTEMPTS
	assert clock.sleeps == [chains.RETRY_BACKOFF_SECONDS]


def test_generate_story_retries_retryable_status_error(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	stub = _install_stub(monkeypatch, [_StatusError(503), _story()])
	clock = _install_clock(monkeypatch, [0.0, 0.0])
	assert chains.generate_story(settings).title == "El gato"
	assert stub.calls == 2
	assert clock.sleeps == [chains.RETRY_BACKOFF_SECONDS]


def test_generate_story_does_not_retry_non_retryable_status_error(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	stub = _install_stub(monkeypatch, [_StatusError(400)])
	clock = _install_clock(monkeypatch, [0.0])
	with pytest.raises(RuntimeError, match="Story generation failed"):
		chains.generate_story(settings)
	assert stub.calls == 1
	assert clock.sleeps == []


def test_lookup_gloss_retries_and_caches_pronunciation(
	settings: Settings,
	database: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	gloss = WordGloss(
		surface="Hola",
		lemma="hola",
		translation="hello",
		pos="INTJ",
		pronunciation="OH-lah",
	)
	stub = _install_stub(monkeypatch, [RuntimeError("temporary"), gloss])
	clock = _install_clock(monkeypatch, [0.0, 0.0])
	result = chains.lookup_gloss(settings, database, "Hola mundo.", "Hola")
	assert result == gloss
	assert stub.calls == 2
	assert clock.sleeps == [chains.RETRY_BACKOFF_SECONDS]

	cached = chains.lookup_gloss(settings, database, "Hola mundo.", "Hola")
	assert cached == gloss
	assert stub.calls == 2


def test_lookup_gloss_returns_none_when_attempts_fail(
	settings: Settings,
	database: Database,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	stub = _install_stub(
		monkeypatch,
		[RuntimeError("first"), RuntimeError("second")],
	)
	clock = _install_clock(monkeypatch, [0.0, 0.0, 0.0])
	assert chains.lookup_gloss(settings, database, "Hola.", "Hola") is None
	assert stub.calls == 2
	assert clock.sleeps == [chains.RETRY_BACKOFF_SECONDS]


def test_check_translation_retries_then_returns_feedback(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	feedback = TranslationFeedback(verdict="Good", corrections=[])
	stub = _install_stub(monkeypatch, [RuntimeError("temporary"), feedback])
	clock = _install_clock(monkeypatch, [0.0, 0.0])
	result = chains.check_translation(settings, "Hola.", "Hello.")
	assert result == feedback
	assert stub.calls == 2
	assert clock.sleeps == [chains.RETRY_BACKOFF_SECONDS]


def test_check_translation_returns_none_after_two_failed_attempts(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	stub = _install_stub(
		monkeypatch,
		[RuntimeError("first"), RuntimeError("second")],
	)
	clock = _install_clock(monkeypatch, [0.0, 0.0, 0.0])
	assert chains.check_translation(settings, "Hola.", "Hello.") is None
	assert stub.calls == 2
	assert clock.sleeps == [chains.RETRY_BACKOFF_SECONDS]


def test_retry_stops_when_deadline_is_exceeded(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	timed = settings.model_copy(update={"llm_timeout": 1.0})
	stub = _install_stub(monkeypatch, [RuntimeError("first"), _story()])
	clock = _install_clock(monkeypatch, [0.0, 10.0])
	with pytest.raises(RuntimeError, match="Story generation failed"):
		chains.generate_story(timed)
	assert stub.calls == 1
	assert clock.sleeps == []


def test_retry_backoff_is_capped_by_remaining_deadline(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	timed = settings.model_copy(update={"llm_timeout": 1.0})
	stub = _install_stub(monkeypatch, [RuntimeError("first"), _story()])
	clock = _install_clock(monkeypatch, [0.0, 1.5])
	result = chains.generate_story(timed)
	assert result.title == "El gato"
	assert stub.calls == 2
	assert clock.sleeps == [0.5]
