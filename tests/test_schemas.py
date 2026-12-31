import pytest
from pydantic import ValidationError

from backend.schemas import (
	ProfileRequest,
	RegenerateRequest,
	SentencePayload,
	StoryPayload,
	TranslationCheckRequest,
	WordGloss,
)


def _gloss(**overrides: object) -> WordGloss:
	values: dict[str, object] = {
		"surface": "Hola,",
		"lemma": "hola",
		"translation": "hello",
		"pos": "INTJ",
	}
	values.update(overrides)
	return WordGloss.model_validate(values)


def test_required_fields_are_enforced() -> None:
	with pytest.raises(ValidationError):
		WordGloss.model_validate({"surface": "x", "lemma": "x", "translation": "x"})


def test_pronunciation_defaults_to_none() -> None:
	assert _gloss().pronunciation is None


def test_pronunciation_is_kept_when_provided() -> None:
	assert _gloss(pronunciation="OH-lah").pronunciation == "OH-lah"


def test_normalized_surface_lowercases_and_strips_punctuation() -> None:
	assert _gloss(surface='"Hola!"').normalized_surface == "hola"


def test_normalized_surface_without_punctuation() -> None:
	assert _gloss(surface="mundo").normalized_surface == "mundo"


def test_normalized_surface_strips_unicode_punctuation() -> None:
	assert _gloss(surface="¿Hola,").normalized_surface == "hola"
	assert _gloss(surface="“Bien”").normalized_surface == "bien"
	assert _gloss(surface="«Hola»").normalized_surface == "hola"
	assert _gloss(surface="espera…").normalized_surface == "espera"


def test_normalized_surface_applies_nfc() -> None:
	assert _gloss(surface="nin\u0303o").normalized_surface == "niño"


def test_sentence_payload_nests_glosses() -> None:
	sentence = SentencePayload(text="Hola, mundo.", glosses=[_gloss(), _gloss(surface="mundo.")])
	assert isinstance(sentence.glosses[0], WordGloss)
	assert sentence.glosses[1].surface == "mundo."


def test_story_payload_round_trips_json() -> None:
	story = StoryPayload(
		title="El gato",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="Hola.", glosses=[_gloss()])],
	)
	assert StoryPayload.model_validate_json(story.model_dump_json()) == story


def test_sentence_payload_requires_glosses() -> None:
	with pytest.raises(ValidationError):
		SentencePayload.model_validate({"text": "Hola."})


def test_profile_request_trims_name_and_rejects_blank() -> None:
	request = ProfileRequest(name="  Study  ")
	assert request.name == "Study"
	assert request.target_lang == "es"
	assert request.ai_key == ""
	with pytest.raises(ValidationError):
		ProfileRequest(name="   ")


def test_profile_request_inherits_settings_validation() -> None:
	with pytest.raises(ValidationError):
		ProfileRequest.model_validate({"name": "Study", "direction": "sideways"})
	with pytest.raises(ValidationError):
		ProfileRequest(name="Study", llm_timeout=0)
	with pytest.raises(ValidationError):
		ProfileRequest(name="Study", voice="  ")


def test_request_length_limits() -> None:
	assert len(RegenerateRequest(topic="x" * 500).topic or "") == 500
	with pytest.raises(ValidationError):
		RegenerateRequest(topic="x" * 501)
	assert len(TranslationCheckRequest(translation="x" * 20_000).translation) == 20_000
	with pytest.raises(ValidationError):
		TranslationCheckRequest(translation="x" * 20_001)
