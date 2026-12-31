from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.config import (
	DEFAULT_DB_PATH,
	DEFAULT_LOOKUP_URL,
	Settings,
	SettingsStore,
	bootstrap_db_path,
	validate_ai_settings,
)
from backend.db import Database


def test_defaults_match_blueprint() -> None:
	settings = Settings()
	assert settings.target_lang == "es"
	assert settings.native_lang == "en"
	assert settings.direction == "ltr"
	assert settings.level == "intermediate"
	assert settings.lookup_url == DEFAULT_LOOKUP_URL
	assert settings.chat_model == "gemma4"
	assert settings.voice == "default"
	assert settings.ai_url == ""
	assert settings.ai_key == ""
	assert settings.llm_timeout == 300.0
	assert settings.db_path == str(Path("~/.local/share/tutor/tutor2.db").expanduser())
	assert DEFAULT_DB_PATH == "~/.local/share/tutor/tutor2.db"


def test_voice_is_trimmed_and_blank_voice_rejected() -> None:
	assert Settings(voice="  emma  ").voice == "emma"
	with pytest.raises(ValidationError):
		Settings(voice="   ")


@pytest.mark.parametrize(
	"kwargs",
	[
		{"direction": "sideways"},
		{"level": "expert"},
		{"llm_timeout": 0},
		{"llm_timeout": -1},
	],
)
def test_invalid_values_rejected(kwargs: dict[str, object]) -> None:
	with pytest.raises(ValidationError):
		Settings.model_validate(kwargs)


def test_api_key_is_not_in_repr() -> None:
	settings = Settings(ai_key="super-secret")
	assert "super-secret" not in repr(settings)


def test_validate_ai_settings_requires_url_and_key() -> None:
	with pytest.raises(ValueError, match="ai_url"):
		validate_ai_settings(Settings())
	with pytest.raises(ValueError, match="ai_key"):
		validate_ai_settings(Settings(ai_url="http://127.0.0.1:1234/v1"))
	validate_ai_settings(Settings(ai_url="http://127.0.0.1:1234/v1", ai_key="secret"))


def test_bootstrap_db_path_defaults_to_tutor2(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.delenv("TUTOR_DB_PATH", raising=False)
	assert bootstrap_db_path() == str(Path("~/.local/share/tutor/tutor2.db").expanduser())


def test_bootstrap_db_path_reads_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	target = tmp_path / "custom.db"
	monkeypatch.setenv("TUTOR_DB_PATH", str(target))
	assert bootstrap_db_path() == str(target)


def test_settings_store_open_seeds_default_profile(tmp_path: Path) -> None:
	db_path = tmp_path / "nested" / "tutor2.db"
	store = SettingsStore.open(str(db_path))
	assert store.settings.db_path == str(db_path)
	assert store.settings.target_lang == "es"
	assert (db_path.parent / "tutor2.key").is_file()
	with Database(db_path) as database:
		profiles = database.list_profiles()
	assert [profile.name for profile in profiles] == ["Default"]
	assert profiles[0].is_active is True


def test_settings_store_open_uses_active_profile_and_refresh(
	tmp_path: Path,
) -> None:
	db_path = tmp_path / "tutor.db"
	with Database(db_path) as database:
		default = database.ensure_active_profile(Settings(db_path=str(db_path)))
		french = database.create_profile(
			"French",
			Settings(db_path=str(db_path), target_lang="fr", direction="rtl"),
		)
	store = SettingsStore.open(str(db_path))
	assert store.settings.target_lang == "es"
	with Database(db_path) as database:
		database.activate_profile(french.id)
	store.refresh()
	assert store.settings.target_lang == "fr"
	assert store.settings.direction == "rtl"
	assert default.id != french.id
