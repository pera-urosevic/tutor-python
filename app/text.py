import string


def tokenize(text: str) -> list[str]:
	return text.split()


def normalize(token: str) -> str:
	return token.lower().strip(string.punctuation)
