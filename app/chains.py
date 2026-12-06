from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from app.config import Settings


def build_chat_model(settings: Settings) -> BaseChatModel:
	return init_chat_model(settings.chat_model, base_url=settings.base_url)
