from backend.text import normalize, tokenize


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
