import os
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


def _validate_direction(value: str) -> None:
	if value not in ("ltr", "rtl"):
		raise ValueError(f"direction must be 'ltr' or 'rtl', got {value!r}")


_LEVELS = ("beginner", "intermediate", "advanced", "proficient", "fluent")


def _validate_level(value: str) -> None:
	if value not in _LEVELS:
		raise ValueError(f"level must be one of {', '.join(_LEVELS)}, got {value!r}")


def _env_default(name: str) -> str:
	return os.environ.get(name, "")


@dataclass
class Settings:
	target_lang: str = "es"
	native_lang: str = "en"
	direction: str = "ltr"
	level: str = "intermediate"
	lookup_url: str = "https://translate.google.com/?text={word}"
	chat_model: str = "gemma4"
	ai_url: str = field(default_factory=lambda: _env_default("AI_API_URL"))
	ai_key: str = field(default_factory=lambda: _env_default("AI_API_KEY"), repr=False)
	db_path: str = "~/.local/share/tutor/tutor.db"

	def __post_init__(self) -> None:
		_validate_direction(self.direction)
		_validate_level(self.level)


def validate_ai_settings(settings: Settings) -> None:
	"""Fail fast when the AI endpoint or credentials are missing."""
	missing = [
		name
		for name, value in (("AI_API_URL", settings.ai_url), ("AI_API_KEY", settings.ai_key))
		if not value.strip()
	]
	if missing:
		raise ValueError(
			f"missing {', '.join(missing)}; set the environment variable or the matching "
			"field in ~/.config/tutor/config.toml"
		)


def load_config() -> Settings:
	settings = Settings()
	config_path = Path("~/.config/tutor/config.toml").expanduser()
	if config_path.is_file():
		with config_path.open("rb") as file:
			file_values = tomllib.load(file)
		for setting_field in fields(Settings):
			if setting_field.name == "ai_key":
				# The API key is a secret: environment only, never the TOML file.
				continue
			value = file_values.get(setting_field.name)
			if isinstance(value, str):
				setattr(settings, setting_field.name, value)
	for setting_field in fields(Settings):
		env_value = os.environ.get(f"TUTOR_{setting_field.name.upper()}")
		if env_value is not None:
			setattr(settings, setting_field.name, env_value)
	settings.db_path = os.path.expanduser(settings.db_path)
	_validate_direction(settings.direction)
	_validate_level(settings.level)
	return settings
