from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from backend.config import ProfileSettings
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


@dataclass(frozen=True)
class WordDraft:
	surface: str
	normalized: str
	gloss: WordGloss | None


@dataclass(frozen=True)
class SentenceDraft:
	text: str
	words: list[WordDraft]


@dataclass(frozen=True)
class StoryDraft:
	title: str
	target_lang: str
	native_lang: str
	sentences: list[SentenceDraft]


StoryState = Literal["idle", "ready", "generating", "error"]


class StorySummaryResponse(BaseModel):
	id: int
	title: str
	created_at: str


class SentenceResponse(BaseModel):
	index: int
	text: str
	tokens: list[str]


class StoryResponse(BaseModel):
	id: int
	title: str
	target_lang: str
	native_lang: str
	sentences: list[SentenceResponse]


class StoryStateResponse(BaseModel):
	state: StoryState
	direction: str
	target_lang: str
	native_lang: str
	selected_story_id: int | None
	stories: list[StorySummaryResponse]
	story: StoryResponse | None


class SelectRequest(BaseModel):
	sentence: int
	token: int
	story_id: int | None = None


class SelectResponse(BaseModel):
	gloss: WordGloss | None
	word_text: str
	sentence_text: str
	lookup_link: str | None
	sentence_lookup_link: str | None
	direction: str
	audio_url: str | None


class RegenerateRequest(BaseModel):
	topic: str | None = Field(default="", max_length=500)


class DeleteStoryRequest(BaseModel):
	story_id: int


class TranslationCheckRequest(BaseModel):
	translation: str = Field(default="", max_length=20_000)
	story_id: int | None = None


class TranslationCheckResponse(BaseModel):
	feedback: TranslationFeedback


class WordsRoundResponse(BaseModel):
	story_id: int
	story_title: str
	direction: str
	sentence_tokens: list[str]
	goal_index: int
	options: list[str]
	answer: str
	gloss: WordGloss
	lookup_link: str | None


class ProfileResponse(BaseModel):
	id: int
	name: str
	is_active: bool
	target_lang: str
	native_lang: str
	direction: str
	level: str
	lookup_url: str
	chat_model: str
	voice: str
	ai_url: str
	has_key: bool
	llm_timeout: float


class ProfileRequest(ProfileSettings):
	name: str = Field(min_length=1)

	@field_validator("name")
	@classmethod
	def _clean_name(cls, value: str) -> str:
		name = value.strip()
		if not name:
			raise ValueError("name must not be blank")
		return name
