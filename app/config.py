import os
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path


def _validate_direction(value: str) -> None:
	if value not in ("ltr", "rtl"):
		raise ValueError(f"direction must be 'ltr' or 'rtl', got {value!r}")


_LEVELS = ("beginner", "intermediate", "advanced", "proficient", "fluent")


def _validate_level(value: str) -> None:
	if value not in _LEVELS:
		raise ValueError(f"level must be one of {', '.join(_LEVELS)}, got {value!r}")


@dataclass
class Settings:
	target_lang: str = "es"
	native_lang: str = "en"
	direction: str = "ltr"
	level: str = "intermediate"
	chat_model: str = "gemma4"
	base_url: str = os.environ.get("OPENAI_BASE_URL", "")
	piper_model: str = "~/.local/share/piper/en_US-lessac-medium.onnx"
	piper_voice: str = "en_US-lessac-medium"
	db_path: str = "~/.local/share/tutor/tutor.db"
	cache_dir: str = "~/.cache/tutor"

	def __post_init__(self) -> None:
		_validate_direction(self.direction)
		_validate_level(self.level)


def load_config() -> Settings:
	settings = Settings()
	config_path = Path("~/.config/tutor/config.toml").expanduser()
	if config_path.is_file():
		with config_path.open("rb") as file:
			file_values = tomllib.load(file)
		for setting_field in fields(Settings):
			value = file_values.get(setting_field.name)
			if isinstance(value, str):
				setattr(settings, setting_field.name, value)
	for setting_field in fields(Settings):
		env_value = os.environ.get(f"TUTOR_{setting_field.name.upper()}")
		if env_value is not None:
			setattr(settings, setting_field.name, env_value)
	settings.piper_model = os.path.expanduser(settings.piper_model)
	settings.db_path = os.path.expanduser(settings.db_path)
	settings.cache_dir = os.path.expanduser(settings.cache_dir)
	_validate_direction(settings.direction)
	_validate_level(settings.level)
	return settings
