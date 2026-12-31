import os
from pathlib import Path

from cryptography.fernet import Fernet

KEY_PREFIX = "enc:v1:"


def key_file_for(db_path: Path) -> Path:
	"""Use a sibling key file derived from the database filename."""
	return db_path.with_suffix(".key")


class KeyCipher:
	"""Encrypt and decrypt API keys at rest with a Fernet key file."""

	def __init__(self, key: bytes) -> None:
		self._fernet = Fernet(key)

	@classmethod
	def for_database(cls, db_path: Path) -> KeyCipher:
		path = key_file_for(db_path)
		path.parent.mkdir(parents=True, exist_ok=True)
		if path.is_file():
			return cls(path.read_bytes().strip())
		key = Fernet.generate_key()
		try:
			descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
		except FileExistsError:
			return cls(path.read_bytes().strip())
		with os.fdopen(descriptor, "wb") as file:
			file.write(key)
		path.chmod(0o600)
		return cls(key)

	def encrypt(self, value: str) -> str:
		if not value:
			return ""
		token = self._fernet.encrypt(value.encode()).decode()
		return f"{KEY_PREFIX}{token}"

	def decrypt(self, stored: str) -> str:
		if not stored:
			return ""
		if not stored.startswith(KEY_PREFIX):
			raise ValueError("stored API key is not encrypted")
		token = stored[len(KEY_PREFIX) :]
		return self._fernet.decrypt(token.encode()).decode()
