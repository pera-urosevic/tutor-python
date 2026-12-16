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


def _validate_timeout(value: float) -> None:
	if value <= 0:
		raise ValueError(f"llm_timeout must be positive, got {value}")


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
	lookup_url: str = "https://translate.google.com/?text={word}"
	chat_model: str = "gemma4"
	ai_url: str = field(default_factory=lambda: _env_default("AI_API_URL"))
	ai_key: str = field(default_factory=lambda: _env_default("AI_API_KEY"), repr=False)
	llm_timeout: float = 300.0
	db_path: str = "~/.local/share/tutor/tutor.db"

	def __post_init__(self) -> None:
		_validate_direction(self.direction)
		_validate_level(self.level)
		_validate_timeout(self.llm_timeout)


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


def _apply(settings: Settings, name: str, value: object) -> None:
	if name == "llm_timeout":
		if isinstance(value, str | int | float) and not isinstance(value, bool):
			settings.llm_timeout = _parse_seconds(name, value)
	elif isinstance(value, str):
		setattr(settings, name, value)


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
			if value is not None:
				_apply(settings, setting_field.name, value)
	for setting_field in fields(Settings):
		env_value = os.environ.get(f"TUTOR_{setting_field.name.upper()}")
		if env_value is not None:
			_apply(settings, setting_field.name, env_value)
	settings.db_path = os.path.expanduser(settings.db_path)
	_validate_direction(settings.direction)
	_validate_level(settings.level)
	return settings
