import hashlib
import logging
import time
from functools import cache

import langcodes
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate

from backend.config import Settings
from backend.db import Database
from backend.schemas import StoryPayload, TranslationFeedback, WordGloss

logger = logging.getLogger(__name__)

LLM_MAX_RETRIES = 0
REQUEST_DEADLINE_FACTOR = 2.0
RETRY_BACKOFF_SECONDS = 1.0
_RETRYABLE_STATUS_CODES = frozenset({408, 409, 425, 429, 500, 502, 503, 504})


def _should_retry(error: Exception) -> bool:
	status_code = getattr(error, "status_code", None)
	return not isinstance(status_code, int) or status_code in _RETRYABLE_STATUS_CODES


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

GLOSS_SYSTEM_PROMPT = (
	"You gloss one word for a language learner. The sentence is in {target_lang} "
	"and the gloss must be in {native_lang}. Use the full sentence as context to "
	"disambiguate the word. Return the surface form as it appears, the lemma, the "
	"translation, the part of speech, and an optional pronunciation."
)
GLOSS_HUMAN_PROMPT = "Sentence: {sentence}\nWord: {token}"

GLOSS_PROMPT = ChatPromptTemplate.from_messages(
	[
		("system", GLOSS_SYSTEM_PROMPT),
		("human", GLOSS_HUMAN_PROMPT),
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
def _chat_model(chat_model: str, ai_url: str, ai_key: str, timeout: float) -> BaseChatModel:
	return init_chat_model(
		chat_model,
		model_provider="openai",
		base_url=ai_url,
		api_key=ai_key,
		timeout=timeout,
		max_retries=LLM_MAX_RETRIES,
	)


def build_chat_model(settings: Settings) -> BaseChatModel:
	"""Return one chat model per configuration, reused across calls."""
	return _chat_model(settings.chat_model, settings.ai_url, settings.ai_key, settings.llm_timeout)


def generate_story(settings: Settings, topic: str | None = None) -> StoryPayload:
	try:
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
	except Exception:
		logger.exception("Story generation failed")
		raise


def check_translation(
	settings: Settings,
	story: StoryPayload,
	translation: str,
) -> TranslationFeedback | None:
	story_text = " ".join(sentence.text for sentence in story.sentences)
	started = time.monotonic()
	deadline = settings.llm_timeout * REQUEST_DEADLINE_FACTOR
	for attempt in range(2):
		feedback: TranslationFeedback | None
		try:
			chain = TRANSLATION_PROMPT | build_chat_model(settings).with_structured_output(
				TranslationFeedback
			)
			result = chain.invoke(
				{
					"target_lang": language_name(settings.target_lang),
					"native_lang": language_name(settings.native_lang),
					"story": story_text,
					"translation": translation,
				}
			)
			feedback = TranslationFeedback.model_validate(result)
		except Exception as error:
			logger.exception("Translation check failed")
			feedback = None
			if not _should_retry(error):
				break
		if feedback is not None:
			return feedback
		remaining = deadline - (time.monotonic() - started)
		if attempt == 1 or remaining <= 0:
			break
		time.sleep(min(RETRY_BACKOFF_SECONDS, remaining))
	return None


def gloss_cache_key(settings: Settings, sentence: str) -> str:
	"""Version the cache by model and prompt so stale glosses are never served."""
	prompt_hash = hashlib.sha256(
		f"{GLOSS_SYSTEM_PROMPT}\n{GLOSS_HUMAN_PROMPT}".encode()
	).hexdigest()[:16]
	version = f"{settings.chat_model}:{prompt_hash}"
	return hashlib.sha256(f"{version}\n{sentence}".encode()).hexdigest()


def lookup_gloss(settings: Settings, db: Database, sentence: str, token: str) -> WordGloss | None:
	context_hash = gloss_cache_key(settings, sentence)
	cached = db.get_gloss(settings.target_lang, settings.native_lang, token, context_hash)
	if cached is not None:
		return cached
	started = time.monotonic()
	deadline = settings.llm_timeout * REQUEST_DEADLINE_FACTOR
	for attempt in range(2):
		try:
			chain = GLOSS_PROMPT | build_chat_model(settings).with_structured_output(WordGloss)
			result = chain.invoke(
				{
					"target_lang": language_name(settings.target_lang),
					"native_lang": language_name(settings.native_lang),
					"sentence": sentence,
					"token": token,
				}
			)
			gloss = WordGloss.model_validate(result)
		except Exception as error:
			logger.exception("Gloss lookup failed for %r", token)
			gloss = None
			if not _should_retry(error):
				break
		if gloss is not None:
			db.put_gloss(settings.target_lang, settings.native_lang, token, context_hash, gloss)
			return gloss
		remaining = deadline - (time.monotonic() - started)
		if attempt == 1 or remaining <= 0:
			break
		time.sleep(min(RETRY_BACKOFF_SECONDS, remaining))
	return None
