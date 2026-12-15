from backend.schemas import SentencePayload, WordGloss
from backend.text import normalize, tokenize
from backend.web.service import resolve_gloss


def test_tokenize_splits_on_whitespace_and_keeps_punctuation() -> None:
	assert tokenize("Hola, mundo.") == ["Hola,", "mundo."]


def test_tokenize_collapses_repeated_whitespace() -> None:
	assert tokenize("  uno\n dos\t tres ") == ["uno", "dos", "tres"]


def test_tokenize_empty_text_returns_empty_list() -> None:
	assert tokenize("") == []


def test_normalize_lowercases_and_strips_surrounding_punctuation() -> None:
	assert normalize('"Hola!"') == "hola"
	assert normalize("mundo.") == "mundo"


def test_normalize_keeps_accents_and_inner_punctuation() -> None:
	assert normalize("niño") == "niño"
	assert normalize("don't") == "don't"


def test_normalize_strips_non_ascii_punctuation() -> None:
	assert normalize("¿Hola,") == "hola"
	assert normalize("¡Claro!") == "claro"
	assert normalize("“Bien”") == "bien"
	assert normalize("«Hola»") == "hola"
	assert normalize("espera…") == "espera"


def test_normalize_applies_nfc() -> None:
	assert normalize("nin\u0303o") == "niño"


def test_resolve_gloss_matches_tokens_with_unicode_punctuation() -> None:
	sentence = SentencePayload(
		text="¿Hola, cómo estás? “Bien”, dijo.",
		glosses=[
			WordGloss(surface="Hola", lemma="hola", translation="hello", pos="INTJ"),
			WordGloss(surface="Bien", lemma="bien", translation="well", pos="ADV"),
		],
	)

	assert resolve_gloss(sentence, "¿Hola,") is not None
	assert resolve_gloss(sentence, "“Bien”,") is not None
