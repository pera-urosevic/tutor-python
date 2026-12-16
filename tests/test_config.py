import os
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from backend.config import Settings, load_config, validate_ai_settings
from backend.web.app import main


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	monkeypatch.setenv("HOME", str(tmp_path))
	for key in list(os.environ):
		if key.startswith("TUTOR_"):
			monkeypatch.delenv(key)


def _write_config(content: str) -> None:
	config_dir = Path("~/.config/tutor").expanduser()
	config_dir.mkdir(parents=True)
	(config_dir / "config.toml").write_text(content)


def test_defaults_without_config_file() -> None:
	settings = load_config()
	assert settings.target_lang == "es"
	assert settings.native_lang == "en"
	assert settings.direction == "ltr"
	assert settings.level == "intermediate"
	assert settings.lookup_url == "https://translate.google.com/?text={word}"
	assert settings.chat_model == "gemma4"
	assert settings.llm_timeout == 300.0
	assert settings.db_path == str(Path("~/.local/share/tutor/tutor.db").expanduser())


def test_toml_values_override_defaults() -> None:
	_write_config('target_lang = "de"\nnative_lang = "it"\n')
	settings = load_config()
	assert settings.target_lang == "de"
	assert settings.native_lang == "it"
	assert settings.chat_model == "gemma4"


def test_environment_overrides_toml(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('target_lang = "de"\n')
	monkeypatch.setenv("TUTOR_TARGET_LANG", "fr")
	assert load_config().target_lang == "fr"


def test_non_string_toml_values_are_ignored() -> None:
	_write_config("target_lang = 42\n")
	assert load_config().target_lang == "es"


def test_direction_toml_override() -> None:
	_write_config('direction = "rtl"\n')
	assert load_config().direction == "rtl"


def test_direction_environment_overrides_toml(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('direction = "rtl"\n')
	monkeypatch.setenv("TUTOR_DIRECTION", "ltr")
	assert load_config().direction == "ltr"


def test_invalid_direction_raises() -> None:
	_write_config('direction = "diagonal"\n')
	with pytest.raises(ValueError):
		load_config()
	with pytest.raises(ValueError):
		Settings(direction="diagonal")


def test_level_toml_override() -> None:
	_write_config('level = "advanced"\n')
	assert load_config().level == "advanced"


def test_level_environment_overrides_toml(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('level = "advanced"\n')
	monkeypatch.setenv("TUTOR_LEVEL", "beginner")
	assert load_config().level == "beginner"


def test_invalid_level_raises() -> None:
	_write_config('level = "expert"\n')
	with pytest.raises(ValueError):
		load_config()
	with pytest.raises(ValueError):
		Settings(level="expert")


def test_lookup_url_toml_override() -> None:
	_write_config('lookup_url = "https://example.com/?q={word}"\n')
	assert load_config().lookup_url == "https://example.com/?q={word}"


def test_lookup_url_environment_overrides_toml(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('lookup_url = "https://example.com/?q={word}"\n')
	monkeypatch.setenv("TUTOR_LOOKUP_URL", "https://dict.example/?w={word}")
	assert load_config().lookup_url == "https://dict.example/?w={word}"


def test_empty_lookup_url_is_allowed() -> None:
	_write_config('lookup_url = ""\n')
	assert load_config().lookup_url == ""


def test_llm_timeout_toml_override() -> None:
	_write_config("llm_timeout = 45.5\n")
	assert load_config().llm_timeout == 45.5


def test_llm_timeout_environment_overrides_toml(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config("llm_timeout = 45.5\n")
	monkeypatch.setenv("TUTOR_LLM_TIMEOUT", "90")
	assert load_config().llm_timeout == 90.0


@pytest.mark.parametrize("value", ["fast", "0", "-1"])
def test_invalid_llm_timeout_raises(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
	monkeypatch.setenv("TUTOR_LLM_TIMEOUT", value)
	with pytest.raises(ValueError):
		load_config()


def test_llm_timeout_must_be_positive() -> None:
	with pytest.raises(ValueError):
		Settings(llm_timeout=0)


def test_ai_key_default_from_environment() -> None:
	assert Settings().ai_key == os.environ.get("AI_API_KEY", "")


def test_ai_key_is_read_from_environment_at_instantiation(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setenv("AI_API_KEY", "fresh-key")
	assert Settings().ai_key == "fresh-key"
	assert load_config().ai_key == "fresh-key"


def test_ai_key_is_not_read_from_toml(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.delenv("AI_API_KEY", raising=False)
	_write_config('ai_key = "from-file"\n')
	assert load_config().ai_key == ""


def test_ai_key_is_hidden_from_repr() -> None:
	assert "secret" not in repr(Settings(ai_key="secret"))


def test_tilde_is_expanded_in_db_path(
	monkeypatch: pytest.MonkeyPatch,
	tmp_path: Path,
) -> None:
	monkeypatch.setenv("TUTOR_DB_PATH", "~/tutor.db")
	settings = load_config()
	assert settings.db_path == str(tmp_path / "tutor.db")


def test_validate_ai_settings_accepts_url_and_key() -> None:
	validate_ai_settings(Settings(ai_url="http://127.0.0.1:1234/v1", ai_key="secret"))


def test_validate_ai_settings_reports_missing_url_and_key() -> None:
	with pytest.raises(ValueError, match="AI_API_URL, AI_API_KEY"):
		validate_ai_settings(Settings(ai_url="", ai_key=""))


def test_validate_ai_settings_reports_missing_key() -> None:
	with pytest.raises(ValueError, match="AI_API_KEY"):
		validate_ai_settings(Settings(ai_url="http://127.0.0.1:1234/v1", ai_key=""))


def test_main_exits_with_clear_message_without_ai_config(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setattr("backend.web.app.load_config", lambda: Settings(ai_url="", ai_key=""))
	with pytest.raises(SystemExit, match="missing AI_API_URL, AI_API_KEY"):
		main()


def test_main_starts_server_with_ai_config(monkeypatch: pytest.MonkeyPatch) -> None:
	settings = Settings(ai_url="http://127.0.0.1:1234/v1", ai_key="secret")
	monkeypatch.setattr("backend.web.app.load_config", lambda: settings)
	run = MagicMock()
	monkeypatch.setattr("backend.web.app.uvicorn.run", run)
	main()
	run.assert_called_once()
	assert run.call_args.args[0].app.state.settings is settings
