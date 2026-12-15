import re
import unicodedata

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
_ABBREVIATIONS = frozenset({"mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "e.g", "i.e"})


def tokenize(text: str) -> list[str]:
	return text.split()


def strip_punctuation(text: str) -> str:
	"""NFC-normalize text and strip leading and trailing Unicode punctuation."""
	normalized = unicodedata.normalize("NFC", text)
	start = 0
	end = len(normalized)
	while start < end and unicodedata.category(normalized[start]).startswith("P"):
		start += 1
	while end > start and unicodedata.category(normalized[end - 1]).startswith("P"):
		end -= 1
	return normalized[start:end]


def normalize(token: str) -> str:
	return strip_punctuation(token.lower())


def split_sentences(text: str) -> list[str]:
	"""Split on newlines and after ., ! or ?, keeping abbreviations like "Mr." joined."""
	parts = [
		part.strip()
		for line in text.splitlines()
		for part in _SENTENCE_BOUNDARY.split(line)
		if part.strip()
	]
	sentences: list[str] = []
	for part in parts:
		if sentences and _ends_with_abbreviation(sentences[-1]):
			sentences[-1] = f"{sentences[-1]} {part}"
		else:
			sentences.append(part)
	return sentences


def _ends_with_abbreviation(text: str) -> bool:
	if not text.endswith("."):
		return False
	return text.rsplit(maxsplit=1)[-1][:-1].lower() in _ABBREVIATIONS
