import stat
from pathlib import Path

import pytest

from backend.crypto import KEY_PREFIX, KeyCipher, key_file_for


def test_key_file_is_sibling_derived_from_db_filename() -> None:
	assert key_file_for(Path("/tmp/data/tutor2.db")) == Path("/tmp/data/tutor2.key")
	assert key_file_for(Path("/tmp/data/custom.db")) == Path("/tmp/data/custom.key")


def test_generates_key_file_with_owner_only_permissions(tmp_path: Path) -> None:
	db_path = tmp_path / "tutor2.db"
	cipher = KeyCipher.for_database(db_path)
	key_path = key_file_for(db_path)
	assert key_path.is_file()
	assert stat.S_IMODE(key_path.stat().st_mode) == 0o600
	assert cipher.encrypt("secret").startswith(KEY_PREFIX)


def test_encrypt_decrypt_round_trip_with_persisted_key(tmp_path: Path) -> None:
	db_path = tmp_path / "tutor2.db"
	first = KeyCipher.for_database(db_path)
	encrypted = first.encrypt("my-api-key")
	assert encrypted.startswith(KEY_PREFIX)
	assert "my-api-key" not in encrypted
	second = KeyCipher.for_database(db_path)
	assert second.decrypt(encrypted) == "my-api-key"


def test_empty_value_stays_empty(tmp_path: Path) -> None:
	cipher = KeyCipher.for_database(tmp_path / "tutor2.db")
	assert cipher.encrypt("") == ""
	assert cipher.decrypt("") == ""


def test_plaintext_value_is_not_accepted(tmp_path: Path) -> None:
	cipher = KeyCipher.for_database(tmp_path / "tutor2.db")
	with pytest.raises(ValueError, match="not encrypted"):
		cipher.decrypt("plaintext-key")
