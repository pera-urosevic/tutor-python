import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DEFAULT_DB_PATH = "~/.local/share/tutor/tutor2.db"
DEFAULT_LOOKUP_URL = "https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}"

Direction = Literal["ltr", "rtl"]
Level = Literal["beginner", "intermediate", "advanced", "proficient", "fluent"]


class ProfileSettings(BaseModel):
	model_config = ConfigDict(frozen=True)

	target_lang: str = "es"
	native_lang: str = "en"
	direction: Direction = "ltr"
	level: Level = "intermediate"
	lookup_url: str = DEFAULT_LOOKUP_URL
	chat_model: str = "gemma4"
	voice: str = "default"
	ai_url: str = ""
	ai_key: str = Field(default="", repr=False)
	llm_timeout: float = Field(default=300.0, gt=0)

	@field_validator("voice")
	@classmethod
	def _clean_voice(cls, value: str) -> str:
		cleaned = value.strip()
		if not cleaned:
			raise ValueError("voice must not be blank")
		return cleaned


class Settings(ProfileSettings):
	db_path: str = Field(default=DEFAULT_DB_PATH, validate_default=True)

	@field_validator("db_path")
	@classmethod
	def _expand_db_path(cls, value: str) -> str:
		return os.path.expanduser(value)


def validate_ai_settings(settings: Settings) -> None:
	"""Report a missing AI endpoint or credentials before calling the model."""
	missing = [
		name
		for name, value in (("ai_url", settings.ai_url), ("ai_key", settings.ai_key))
		if not value.strip()
	]
	if missing:
		raise ValueError(f"missing {', '.join(missing)}; configure them in a profile")


def bootstrap_db_path() -> str:
	"""Return the database location; it is the only environment setting."""
	return os.path.expanduser(os.environ.get("TUTOR_DB_PATH", DEFAULT_DB_PATH))


class SettingsStore:
	"""Mutable settings holder, refreshed from the active profile after mutations."""

	def __init__(self, settings: Settings) -> None:
		self._settings = settings

	@property
	def settings(self) -> Settings:
		return self._settings

	@classmethod
	def open(cls, db_path: str, *, defaults: Settings | None = None) -> SettingsStore:
		from backend.db import Database

		resolved_path = os.path.expanduser(db_path)
		with Database(Path(resolved_path)) as database:
			profile = database.ensure_active_profile(
				defaults if defaults is not None else Settings(db_path=resolved_path)
			)
			active_settings = profile.to_settings(resolved_path)
		return cls(active_settings)

	def refresh(self) -> Settings:
		from backend.db import Database

		db_path = self._settings.db_path
		with Database(Path(db_path)) as database:
			profile = database.ensure_active_profile(Settings(db_path=db_path))
			self._settings = profile.to_settings(db_path)
		return self._settings
