from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate

from app.config import Settings
from app.schemas import StoryPayload

STORY_PROMPT = ChatPromptTemplate.from_messages(
	[
		(
			"system",
			(
				"You write short stories for language learners. Write the story in {target_lang}. "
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


def build_chat_model(settings: Settings) -> BaseChatModel:
	return init_chat_model(settings.chat_model, base_url=settings.base_url)


def generate_story(settings: Settings, topic: str | None = None) -> StoryPayload:
	chain = STORY_PROMPT | build_chat_model(settings).with_structured_output(StoryPayload)
	result = chain.invoke(
		{
			"target_lang": settings.target_lang,
			"native_lang": settings.native_lang,
			"topic": topic or "an everyday situation",
		}
	)
	return StoryPayload.model_validate(result)
