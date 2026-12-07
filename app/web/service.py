import hashlib
from pathlib import Path

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, WordGloss
from app.text import normalize

IDLE_TEXT = "Select a word"
LOOKUP_ERROR_TEXT = "Could not look up this word."


def find_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	surface = normalize(token)
	for gloss in sentence.glosses:
		if gloss.normalized_surface == surface:
			return gloss
	return None


def context_hash(sentence: str) -> str:
	return hashlib.sha256(sentence.encode()).hexdigest()


def lookup_missing_gloss(settings: Settings, sentence: str, token: str) -> WordGloss | None:
	database = Database(Path(settings.db_path))
	try:
		cached = database.get_gloss(
			settings.target_lang,
			settings.native_lang,
			token,
			context_hash(sentence),
		)
		if cached is not None:
			return cached
		gloss = chains.lookup_gloss(settings, database, sentence, token)
		if gloss is not None:
			database.put_gloss(
				settings.target_lang,
				settings.native_lang,
				token,
				context_hash(sentence),
				gloss,
			)
		return gloss
	finally:
		database.close()
