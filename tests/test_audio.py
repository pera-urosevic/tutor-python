import subprocess
from pathlib import Path
from typing import cast

import pytest

from backend.audio import TTS_TIMEOUT_SECONDS, synthesize_sentence


def _completed(command: list[str], returncode: int) -> subprocess.CompletedProcess[bytes]:
	return subprocess.CompletedProcess(command, returncode, stdout=b"", stderr=b"")


def test_synthesize_sentence_runs_tts_and_returns_ogg_bytes(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	captured: dict[str, object] = {}

	def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		captured["command"] = command
		captured["kwargs"] = kwargs
		Path(command[2]).write_bytes(b"OggS-test")
		return _completed(command, 0)

	monkeypatch.setattr(subprocess, "run", fake_run)
	assert synthesize_sentence("Hola.", "es", "emma") == b"OggS-test"
	command = cast(list[str], captured["command"])
	assert command[:2] == ["tts", "--write"]
	assert Path(command[2]).name == "speech.ogg"
	assert command[3:] == ["Hola.", "es", "emma"]
	kwargs = cast(dict[str, object], captured["kwargs"])
	assert kwargs == {
		"capture_output": True,
		"timeout": TTS_TIMEOUT_SECONDS,
		"check": False,
	}


def test_synthesize_sentence_returns_none_for_nonzero_exit(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		Path(command[2]).write_bytes(b"ignored")
		return _completed(command, 1)

	monkeypatch.setattr(subprocess, "run", fake_run)
	assert synthesize_sentence("Hola.", "es", "emma") is None


def test_synthesize_sentence_returns_none_for_missing_executable(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		raise FileNotFoundError("tts")

	monkeypatch.setattr(subprocess, "run", fake_run)
	assert synthesize_sentence("Hola.", "es", "emma") is None


def test_synthesize_sentence_returns_none_on_timeout(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		raise subprocess.TimeoutExpired(command, TTS_TIMEOUT_SECONDS)

	monkeypatch.setattr(subprocess, "run", fake_run)
	assert synthesize_sentence("Hola.", "es", "emma") is None


def test_synthesize_sentence_returns_none_on_os_error(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		raise OSError("cannot execute")

	monkeypatch.setattr(subprocess, "run", fake_run)
	assert synthesize_sentence("Hola.", "es", "emma") is None


def test_synthesize_sentence_returns_none_when_output_is_missing(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		return _completed(command, 0)

	monkeypatch.setattr(subprocess, "run", fake_run)
	assert synthesize_sentence("Hola.", "es", "emma") is None
