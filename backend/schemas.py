from pydantic import BaseModel

from backend.text import strip_punctuation


class WordGloss(BaseModel):
	surface: str
	lemma: str
	translation: str
	pos: str
	pronunciation: str | None = None

	@property
	def normalized_surface(self) -> str:
		return strip_punctuation(self.surface.lower())


class SentencePayload(BaseModel):
	text: str
	glosses: list[WordGloss]


class StoryPayload(BaseModel):
	title: str
	target_lang: str
	native_lang: str
	sentences: list[SentencePayload]


class TranslationCorrection(BaseModel):
	original: str
	corrected: str
	explanation: str


class TranslationFeedback(BaseModel):
	verdict: str
	corrections: list[TranslationCorrection]
