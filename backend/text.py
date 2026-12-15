import unicodedata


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
