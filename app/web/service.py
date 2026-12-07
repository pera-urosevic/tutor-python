from app.schemas import SentencePayload, WordGloss
from app.text import normalize

IDLE_TEXT = "Select a word"


def find_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	surface = normalize(token)
	for gloss in sentence.glosses:
		if gloss.normalized_surface == surface:
			return gloss
	return None
