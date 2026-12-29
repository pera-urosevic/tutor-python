import os
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from backend.config import (
	Settings,
	SettingsStore,
	bootstrap_db_path,
	load_config,
	validate_ai_settings,
)
from backend.db import Database
from backend.web.app import main


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	monkeypatch.setenv("HOME", str(tmp_path))
	monkeypatch.setenv("TUTOR_DB_PATH", str(tmp_path / "tutor.db"))
	for key in list(os.environ):
		if key.startswith("TUTOR_") and key != "TUTOR_DB_PATH":
			monkeypatch.delenv(key)
	for key in ("AI_API_URL", "AI_API_KEY"):
		monkeypatch.delenv(key, raising=False)


def _write_config(content: str) -> Path:
	config_dir = Path("~/.config/tutor").expanduser()
	config_dir.mkdir(parents=True, exist_ok=True)
	config_path = config_dir / "config.toml"
	config_path.write_text(content)
	return config_path


def test_defaults_without_config_file() -> None:
	settings = load_config()
	assert settings.target_lang == "es"
	assert settings.native_lang == "en"
	assert settings.direction == "ltr"
	assert settings.level == "intermediate"
	assert (
		settings.lookup_url
		== "https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}"
	)
	assert settings.chat_model == "gemma4"
	assert settings.voice == "default"
	assert settings.llm_timeout == 300.0
	assert settings.db_path == os.environ["TUTOR_DB_PATH"]


def test_db_path_comes_from_the_environment(
	monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
	other_db = tmp_path / "other.db"
	monkeypatch.setenv("TUTOR_DB_PATH", str(other_db))
	assert load_config().db_path == str(other_db)
	assert other_db.is_file()


def test_tilde_is_expanded_in_db_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	monkeypatch.setenv("TUTOR_DB_PATH", "~/tutor.db")
	assert load_config().db_path == str(tmp_path / "tutor.db")


def test_bootstrap_db_path_uses_the_default(
	monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
	monkeypatch.delenv("TUTOR_DB_PATH")
	assert bootstrap_db_path() == str(tmp_path / ".local/share/tutor/tutor.db")


def test_toml_values_are_imported_on_the_first_migration() -> None:
	_write_config('target_lang = "de"\nnative_lang = "it"\n')
	settings = load_config()
	assert settings.target_lang == "de"
	assert settings.native_lang == "it"
	assert settings.chat_model == "gemma4"


def test_environment_overrides_toml_on_the_first_migration(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	_write_config('target_lang = "de"\n')
	monkeypatch.setenv("TUTOR_TARGET_LANG", "fr")
	assert load_config().target_lang == "fr"


def test_legacy_config_is_imported_once() -> None:
	config_path = _write_config('target_lang = "de"\n')
	assert load_config().target_lang == "de"

	config_path.write_text('target_lang = "fr"\n')

	assert load_config().target_lang == "de"
	assert config_path.read_text() == 'target_lang = "fr"\n'


def test_environment_is_ignored_after_the_first_migration(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	assert load_config().target_lang == "es"

	monkeypatch.setenv("TUTOR_TARGET_LANG", "fr")

	assert load_config().target_lang == "es"


def test_invalid_legacy_config_is_ignored_after_the_first_migration() -> None:
	assert load_config().target_lang == "es"

	_write_config('direction = "diagonal"\n')

	assert load_config().direction == "ltr"


def test_non_string_toml_values_are_ignored() -> None:
	_write_config("target_lang = 42\n")
	assert load_config().target_lang == "es"


def test_direction_is_imported_from_toml() -> None:
	_write_config('direction = "rtl"\n')
	assert load_config().direction == "rtl"


def test_environment_overrides_toml_direction(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('direction = "rtl"\n')
	monkeypatch.setenv("TUTOR_DIRECTION", "ltr")
	assert load_config().direction == "ltr"


def test_invalid_direction_raises(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('direction = "diagonal"\n')
	with pytest.raises(ValueError):
		load_config()
	with pytest.raises(ValueError):
		Settings(direction="diagonal")


def test_level_is_imported_from_toml() -> None:
	_write_config('level = "advanced"\n')
	assert load_config().level == "advanced"


def test_environment_overrides_toml_level(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('level = "advanced"\n')
	monkeypatch.setenv("TUTOR_LEVEL", "beginner")
	assert load_config().level == "beginner"


def test_invalid_level_raises() -> None:
	_write_config('level = "expert"\n')
	with pytest.raises(ValueError):
		load_config()
	with pytest.raises(ValueError):
		Settings(level="expert")


def test_voice_is_imported_from_toml_and_trimmed() -> None:
	_write_config('voice = "  en_US  "\n')
	assert load_config().voice == "en_US"


def test_environment_overrides_toml_voice(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('voice = "en_US"\n')
	monkeypatch.setenv("TUTOR_VOICE", "fr_FR")
	assert load_config().voice == "fr_FR"


@pytest.mark.parametrize("value", ["", "   "])
def test_blank_voice_raises(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
	monkeypatch.setenv("TUTOR_VOICE", value)
	with pytest.raises(ValueError):
		load_config()
	with pytest.raises(ValueError):
		Settings(voice=value)


def test_lookup_url_is_imported_from_toml() -> None:
	_write_config('lookup_url = "https://example.com/?q={word}"\n')
	assert load_config().lookup_url == "https://example.com/?q={word}"


def test_environment_overrides_toml_lookup_url(monkeypatch: pytest.MonkeyPatch) -> None:
	_write_config('lookup_url = "https://example.com/?q={word}"\n')
	monkeypatch.setenv("TUTOR_LOOKUP_URL", "https://dict.example/?w={word}")
	assert load_config().lookup_url == "https://dict.example/?w={word}"


def test_empty_lookup_url_is_allowed() -> None:
	_write_config('lookup_url = ""\n')
	assert load_config().lookup_url == ""


def test_llm_timeout_is_imported_from_toml() -> None:
	_write_config("llm_timeout = 45.5\n")
	assert load_config().llm_timeout == 45.5


def test_environment_overrides_toml_llm_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_ai_settings_are_imported_from_environment_once(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setenv("AI_API_URL", "http://127.0.0.1:1234/v1")
	monkeypatch.setenv("AI_API_KEY", "secret")

	settings = load_config()

	assert settings.ai_url == "http://127.0.0.1:1234/v1"
	assert settings.ai_key == "secret"

	monkeypatch.setenv("AI_API_KEY", "rotated")
	assert load_config().ai_key == "secret"


def test_ai_key_is_not_read_from_toml(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.delenv("AI_API_KEY", raising=False)
	_write_config('ai_key = "from-file"\n')
	assert load_config().ai_key == ""


def test_ai_key_is_hidden_from_repr() -> None:
	assert "secret" not in repr(Settings(ai_key="secret"))


def test_legacy_toml_db_path_is_ignored() -> None:
	_write_config('db_path = "/elsewhere/tutor.db"\n')
	assert load_config().db_path == os.environ["TUTOR_DB_PATH"]


def test_settings_store_refreshes_from_the_active_profile() -> None:
	store = SettingsStore.open(bootstrap_db_path())
	db_path = store.settings.db_path
	database = Database(Path(db_path))
	try:
		active = database.active_profile()
		assert active is not None
		database.update_profile(active.id, active.name, Settings(target_lang="fr", db_path=db_path))
	finally:
		database.close()

	refreshed = store.refresh()

	assert refreshed.target_lang == "fr"
	assert store.settings is refreshed


def test_settings_store_recreates_the_default_profile_when_empty() -> None:
	store = SettingsStore.open(bootstrap_db_path())
	database = Database(Path(store.settings.db_path))
	try:
		for profile in database.list_profiles():
			database.delete_profile(profile.id)
	finally:
		database.close()

	refreshed = store.refresh()

	assert refreshed.target_lang == "es"
	assert refreshed.db_path == store.settings.db_path
	database = Database(Path(store.settings.db_path))
	try:
		profiles = database.list_profiles()
	finally:
		database.close()
	assert [profile.name for profile in profiles] == ["Default"]


def test_validate_ai_settings_accepts_url_and_key() -> None:
	validate_ai_settings(Settings(ai_url="http://127.0.0.1:1234/v1", ai_key="secret"))


def test_validate_ai_settings_reports_missing_url_and_key() -> None:
	with pytest.raises(ValueError, match="ai_url, ai_key"):
		validate_ai_settings(Settings(ai_url="", ai_key=""))


def test_validate_ai_settings_reports_missing_key() -> None:
	with pytest.raises(ValueError, match="ai_key"):
		validate_ai_settings(Settings(ai_url="http://127.0.0.1:1234/v1", ai_key=""))


def test_main_starts_server_without_ai_config(monkeypatch: pytest.MonkeyPatch) -> None:
	settings = Settings(ai_url="", ai_key="")
	monkeypatch.setattr("backend.web.app.load_config", lambda: settings)
	run = MagicMock()
	monkeypatch.setattr("backend.web.app.uvicorn.run", run)
	main()
	run.assert_called_once()
	assert run.call_args.args[0].app.state.settings is settings


def test_main_starts_server_with_ai_config(monkeypatch: pytest.MonkeyPatch) -> None:
	settings = Settings(ai_url="http://127.0.0.1:1234/v1", ai_key="secret")
	monkeypatch.setattr("backend.web.app.load_config", lambda: settings)
	run = MagicMock()
	monkeypatch.setattr("backend.web.app.uvicorn.run", run)
	main()
	run.assert_called_once()
	assert run.call_args.args[0].app.state.settings_store.settings is settings
