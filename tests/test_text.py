import pytest

from backend.schemas import SentencePayload, WordGloss
from backend.text import normalize, split_sentences, tokenize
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


def test_split_sentences_splits_on_newlines() -> None:
	assert split_sentences("Primera línea\nSegunda línea\n\nTercera") == [
		"Primera línea",
		"Segunda línea",
		"Tercera",
	]


def test_split_sentences_keeps_abbreviations_joined() -> None:
	assert split_sentences("Mr. Smith arrived. Dr. Jones left.") == [
		"Mr. Smith arrived.",
		"Dr. Jones left.",
	]


def test_split_sentences_splits_on_question_and_exclamation_marks() -> None:
	assert split_sentences("¿Cómo estás?  ¡Muy bien!  Gracias.") == [
		"¿Cómo estás?",
		"¡Muy bien!",
		"Gracias.",
	]


def test_split_sentences_handles_blank_text() -> None:
	assert split_sentences("") == []
	assert split_sentences(" \n\t ") == []


def test_split_sentences_keeps_text_without_terminal_punctuation_whole() -> None:
	assert split_sentences("una frase sin puntuación") == ["una frase sin puntuación"]


def test_normalize_returns_empty_for_punctuation_only_tokens() -> None:
	assert normalize("...") == ""
	assert normalize("¡!") == ""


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


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_resolve_gloss_merges_split_word_regardless_of_gloss_order(
	order: tuple[int, int],
) -> None:
	glosses = [
		WordGloss(surface="pre", lemma="pre", translation="before", pos="prefix"),
		WordGloss(surface="fix", lemma="fix", translation="attach", pos="root"),
	]
	sentence = SentencePayload(text="prefix", glosses=[glosses[index] for index in order])

	merged = resolve_gloss(sentence, "prefix")

	assert merged is not None
	assert merged.surface == "prefix"
	assert merged.translation == "before attach"
	assert merged.pos == "root"
