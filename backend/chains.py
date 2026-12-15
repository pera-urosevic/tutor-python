import hashlib
import time
from functools import cache

import langcodes
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate

from backend.config import Settings
from backend.db import Database
from backend.schemas import StoryPayload, TranslationFeedback, WordGloss

LLM_TIMEOUT_SECONDS = 120.0
LLM_MAX_RETRIES = 0
REQUEST_DEADLINE_SECONDS = 180.0

STORY_PROMPT = ChatPromptTemplate.from_messages(
	[
		(
			"system",
			(
				"You write short stories for language learners. Write the story in {target_lang}. "
				"Aim for a {level} level. "
				"Gloss every word in {native_lang}. Return a title in {target_lang}, the "
				"target_lang and native_lang language codes, and the story as a list of sentences. "
				"For each sentence provide the text and one WordGloss per word: the surface form as "
				"it appears, the lemma, the {native_lang} translation, the part of speech, and an "
				"optional pronunciation."
			),
		),
		("human", "Write a short story about {topic}."),
	]
)

GLOSS_PROMPT = ChatPromptTemplate.from_messages(
	[
		(
			"system",
			(
				"You gloss one word for a language learner. The sentence is in {target_lang} "
				"and the gloss must be in {native_lang}. Use the full sentence as context to "
				"disambiguate the word. Return the surface form as it appears, the lemma, the "
				"translation, the part of speech, and an optional pronunciation."
			),
		),
		("human", "Sentence: {sentence}\nWord: {token}"),
	]
)

TRANSLATION_PROMPT = ChatPromptTemplate.from_messages(
	[
		(
			"system",
			(
				"You review a language learner's translation. The story is in {target_lang} "
				"and the learner translated it into {native_lang}. Compare the translation "
				"with the story. Return a short verdict in {native_lang} and a list of "
				"corrections: the learner's original text, the corrected text, and an "
				"explanation of at most one sentence in {native_lang}. Return an empty "
				"correction list when the translation is already good."
			),
		),
		("human", "Story:\n{story}\n\nLearner translation:\n{translation}"),
	]
)


def language_name(code: str) -> str:
	try:
		return langcodes.Language.get(code).display_name()
	except ValueError:
		return code


@cache
def _chat_model(chat_model: str, ai_url: str, ai_key: str) -> BaseChatModel:
	return init_chat_model(
		chat_model,
		model_provider="openai",
		base_url=ai_url,
		api_key=ai_key,
		timeout=LLM_TIMEOUT_SECONDS,
		max_retries=LLM_MAX_RETRIES,
	)


def build_chat_model(settings: Settings) -> BaseChatModel:
	"""Return one chat model per configuration, reused across calls."""
	return _chat_model(settings.chat_model, settings.ai_url, settings.ai_key)


def generate_story(settings: Settings, topic: str | None = None) -> StoryPayload:
	chain = STORY_PROMPT | build_chat_model(settings).with_structured_output(StoryPayload)
	result = chain.invoke(
		{
			"target_lang": language_name(settings.target_lang),
			"native_lang": language_name(settings.native_lang),
			"level": settings.level,
			"topic": topic or "an everyday situation",
		}
	)
	return StoryPayload.model_validate(result)


def check_translation(
	settings: Settings,
	story: StoryPayload,
	translation: str,
) -> TranslationFeedback | None:
	chain = TRANSLATION_PROMPT | build_chat_model(settings).with_structured_output(
		TranslationFeedback
	)
	story_text = " ".join(sentence.text for sentence in story.sentences)
	started = time.monotonic()
	for _attempt in range(2):
		feedback: TranslationFeedback | None
		try:
			result = chain.invoke(
				{
					"target_lang": language_name(settings.target_lang),
					"native_lang": language_name(settings.native_lang),
					"story": story_text,
					"translation": translation,
				}
			)
			feedback = TranslationFeedback.model_validate(result)
		except Exception:
			feedback = None
		if feedback is not None:
			return feedback
		if time.monotonic() - started >= REQUEST_DEADLINE_SECONDS:
			break
	return None


def lookup_gloss(settings: Settings, db: Database, sentence: str, token: str) -> WordGloss | None:
	context_hash = hashlib.sha256(sentence.encode()).hexdigest()
	cached = db.get_gloss(settings.target_lang, settings.native_lang, token, context_hash)
	if cached is not None:
		return cached
	chain = GLOSS_PROMPT | build_chat_model(settings).with_structured_output(WordGloss)
	started = time.monotonic()
	for _attempt in range(2):
		try:
			result = chain.invoke(
				{
					"target_lang": language_name(settings.target_lang),
					"native_lang": language_name(settings.native_lang),
					"sentence": sentence,
					"token": token,
				}
			)
			gloss = WordGloss.model_validate(result)
		except Exception:
			gloss = None
		if gloss is not None:
			db.put_gloss(settings.target_lang, settings.native_lang, token, context_hash, gloss)
			return gloss
		if time.monotonic() - started >= REQUEST_DEADLINE_SECONDS:
			break
	return None
