import os
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

DEFAULT_DB_PATH = "~/.local/share/tutor/tutor.db"
LEGACY_CONFIG_PATH = "~/.config/tutor/config.toml"


def _validate_direction(value: str) -> None:
	if value not in ("ltr", "rtl"):
		raise ValueError(f"direction must be 'ltr' or 'rtl', got {value!r}")


_LEVELS = ("beginner", "intermediate", "advanced", "proficient", "fluent")


def _validate_level(value: str) -> None:
	if value not in _LEVELS:
		raise ValueError(f"level must be one of {', '.join(_LEVELS)}, got {value!r}")


def _validate_timeout(value: float) -> None:
	if value <= 0:
		raise ValueError(f"llm_timeout must be positive, got {value}")


def _validate_voice(value: str) -> None:
	if not value:
		raise ValueError("voice must not be blank")


def _parse_seconds(name: str, value: str | float) -> float:
	try:
		seconds = float(value)
	except ValueError:
		raise ValueError(f"{name} must be a number of seconds, got {value!r}") from None
	_validate_timeout(seconds)
	return seconds


@dataclass
class Settings:
	target_lang: str = "es"
	native_lang: str = "en"
	direction: str = "ltr"
	level: str = "intermediate"
	lookup_url: str = "https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}"
	chat_model: str = "gemma4"
	voice: str = "default"
	ai_url: str = ""
	ai_key: str = field(default="", repr=False)
	llm_timeout: float = 300.0
	db_path: str = DEFAULT_DB_PATH

	def __post_init__(self) -> None:
		self.db_path = os.path.expanduser(self.db_path)
		_validate_direction(self.direction)
		_validate_level(self.level)
		_validate_timeout(self.llm_timeout)
		self.voice = self.voice.strip()
		_validate_voice(self.voice)


def validate_ai_settings(settings: Settings) -> None:
	"""Report a missing AI endpoint or credentials before calling the model."""
	missing = [
		name
		for name, value in (("ai_url", settings.ai_url), ("ai_key", settings.ai_key))
		if not value.strip()
	]
	if missing:
		raise ValueError(f"missing {', '.join(missing)}; configure them in a profile")


def _apply(settings: Settings, name: str, value: object) -> None:
	if name == "llm_timeout":
		if isinstance(value, str | int | float) and not isinstance(value, bool):
			settings.llm_timeout = _parse_seconds(name, value)
	elif isinstance(value, str):
		setattr(settings, name, value)


def legacy_settings(db_path: str) -> Settings:
	"""Read the pre-database TOML/environment configuration imported once."""
	settings = Settings(
		ai_url=os.environ.get("AI_API_URL", ""),
		ai_key=os.environ.get("AI_API_KEY", ""),
		db_path=db_path,
	)
	config_path = Path(LEGACY_CONFIG_PATH).expanduser()
	if config_path.is_file():
		with config_path.open("rb") as file:
			file_values = tomllib.load(file)
		for setting_field in fields(Settings):
			if setting_field.name in {"ai_key", "db_path"}:
				# The API key is a secret (environment only) and the database
				# location is bootstrapped from TUTOR_DB_PATH.
				continue
			value = file_values.get(setting_field.name)
			if value is not None:
				_apply(settings, setting_field.name, value)
	for setting_field in fields(Settings):
		if setting_field.name == "db_path":
			continue
		env_value = os.environ.get(f"TUTOR_{setting_field.name.upper()}")
		if env_value is not None:
			_apply(settings, setting_field.name, env_value)
	_validate_direction(settings.direction)
	_validate_level(settings.level)
	settings.voice = settings.voice.strip()
	_validate_voice(settings.voice)
	return settings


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
	def open(cls, db_path: str) -> SettingsStore:
		store = cls(Settings(db_path=db_path))
		store.refresh()
		return store

	def refresh(self) -> Settings:
		from backend.db import SCHEMA_VERSION, Database

		db_path = self._settings.db_path
		database = Database(Path(db_path))
		try:
			if database.migrated_from < SCHEMA_VERSION and not database.list_profiles():
				database.seed_profile(legacy_settings(db_path))
			profile = database.ensure_default_profile(Settings(db_path=db_path))
		finally:
			database.close()
		self._settings = profile.to_settings(db_path)
		return self._settings


def load_config() -> Settings:
	"""Load the active profile, importing the legacy config on the first migration."""
	return SettingsStore.open(bootstrap_db_path()).settings
