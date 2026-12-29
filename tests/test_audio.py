import logging
import subprocess
from pathlib import Path

import pytest

from backend.audio import synthesize_sentence


def test_runs_tts_with_expected_args_timeout_and_reads_output(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	recorded: list[tuple[list[str], dict[str, object]]] = []
	output_paths: list[Path] = []

	def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		recorded.append((command, kwargs))
		output_path = Path(command[2])
		output_paths.append(output_path)
		output_path.write_bytes(b"OggS-audio")
		return subprocess.CompletedProcess(command, 0)

	monkeypatch.setattr("backend.audio.subprocess.run", fake_run)

	assert synthesize_sentence("Hola mundo.", "es", "emma") == b"OggS-audio"

	command, kwargs = recorded[0]
	assert command[:2] == ["tts", "--write"]
	assert Path(command[2]).suffix == ".ogg"
	assert command[3:] == ["Hola mundo.", "es", "emma"]
	assert kwargs == {"capture_output": True, "timeout": 30, "check": False}
	assert not output_paths[0].exists()
	assert not output_paths[0].parent.exists()


def test_uses_a_unique_temp_file_per_call(monkeypatch: pytest.MonkeyPatch) -> None:
	paths: list[Path] = []

	def fake_run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
		output_path = Path(command[2])
		paths.append(output_path)
		output_path.write_bytes(b"OggS-audio")
		return subprocess.CompletedProcess(command, 0)

	monkeypatch.setattr("backend.audio.subprocess.run", fake_run)

	assert synthesize_sentence("Uno.", "es", "emma") == b"OggS-audio"
	assert synthesize_sentence("Dos.", "es", "emma") == b"OggS-audio"
	assert paths[0] != paths[1]


def test_returns_none_and_logs_when_tts_is_missing(
	monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
	def missing(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
		raise FileNotFoundError(command[0])

	monkeypatch.setattr("backend.audio.subprocess.run", missing)
	with caplog.at_level(logging.ERROR, logger="backend.audio"):
		result = synthesize_sentence("Hola.", "es", "emma")

	assert result is None
	assert "tts" in caplog.text


def test_returns_none_logs_and_cleans_up_on_nonzero_exit(
	monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
	output_paths: list[Path] = []

	def failing(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
		output_path = Path(command[2])
		output_paths.append(output_path)
		output_path.write_bytes(b"partial")
		return subprocess.CompletedProcess(command, 2, stderr=b"bad voice")

	monkeypatch.setattr("backend.audio.subprocess.run", failing)
	with caplog.at_level(logging.ERROR, logger="backend.audio"):
		result = synthesize_sentence("Hola.", "es", "missing")

	assert result is None
	assert "status 2" in caplog.text
	assert not output_paths[0].exists()
	assert not output_paths[0].parent.exists()


def test_returns_none_and_logs_on_timeout(
	monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
	def timing_out(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
		timeout = kwargs.get("timeout")
		assert isinstance(timeout, int)
		raise subprocess.TimeoutExpired(command, timeout)

	monkeypatch.setattr("backend.audio.subprocess.run", timing_out)
	with caplog.at_level(logging.ERROR, logger="backend.audio"):
		result = synthesize_sentence("Hola.", "es", "emma")

	assert result is None
	assert "timed out" in caplog.text


def test_returns_none_and_logs_when_output_file_is_missing(
	monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
	def no_output(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
		return subprocess.CompletedProcess(command, 0)

	monkeypatch.setattr("backend.audio.subprocess.run", no_output)
	with caplog.at_level(logging.ERROR, logger="backend.audio"):
		result = synthesize_sentence("Hola.", "es", "emma")

	assert result is None
	assert "did not write" in caplog.text
