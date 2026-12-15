import pytest
from pydantic import ValidationError

from backend.schemas import SentencePayload, StoryPayload, WordGloss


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
