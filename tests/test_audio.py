import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from app.audio import cache_key, cache_path, synthesize


def _model(tmp_path: Path) -> Path:
	model = tmp_path / "voice.onnx"
	model.write_bytes(b"model")
	return model


def _write_output(command: list[str]) -> None:
	Path(command[command.index("--output_file") + 1]).write_bytes(b"RIFF")


def _fake_piper(command: list[str], **_: object) -> Mock:
	_write_output(command)
	return Mock(returncode=0)


def _failing_piper(command: list[str], **_: object) -> Mock:
	_write_output(command)
	return Mock(returncode=1)


def _find_piper(_: str) -> str | None:
	return "/usr/bin/piper"


def test_cache_key_is_stable() -> None:
	assert cache_key("hola", "v", "piper") == cache_key("hola", "v", "piper")


@pytest.mark.parametrize(
	("first", "second"),
	[
		(("hola", "v", "piper"), ("adios", "v", "piper")),
		(("hola", "v", "piper"), ("hola", "otra", "piper")),
		(("hola", "v", "piper"), ("hola", "v", "mpv")),
	],
)
def test_cache_key_changes_when_inputs_change(
	first: tuple[str, str, str], second: tuple[str, str, str]
) -> None:
	assert cache_key(*first) != cache_key(*second)


def test_cache_path_is_under_audio_directory(tmp_path: Path) -> None:
	expected = tmp_path / "audio" / f"{cache_key('hola', 'v', 'piper')}.wav"
	assert cache_path(tmp_path, "hola", "v", "piper") == expected


def test_synthesize_reuses_cached_wav(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	mock_run = Mock()
	monkeypatch.setattr(subprocess, "run", mock_run)
	cached = cache_path(tmp_path, "hola", "v", "piper")
	cached.parent.mkdir(parents=True)
	cached.write_bytes(b"RIFF")
	result = synthesize("hola", model=tmp_path / "missing.onnx", voice="v", cache_dir=tmp_path)
	assert result == cached
	mock_run.assert_not_called()


def test_synthesize_invokes_piper_on_miss(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	mock_run = Mock(side_effect=_fake_piper)
	monkeypatch.setattr(subprocess, "run", mock_run)
	monkeypatch.setattr(shutil, "which", _find_piper)
	model = _model(tmp_path)
	path = synthesize("hola", model=model, voice="v", cache_dir=tmp_path)
	assert path == cache_path(tmp_path, "hola", "v", "piper")
	assert path is not None
	assert path.read_bytes() == b"RIFF"
	mock_run.assert_called_once()
	assert mock_run.call_args is not None
	command: list[str] = mock_run.call_args.args[0]
	assert command[0] == "piper"
	assert command[command.index("--model") + 1] == str(model)
	assert "--output_file" in command


def test_synthesize_returns_none_without_binary(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	def no_piper(_: str) -> str | None:
		return None

	monkeypatch.setattr(shutil, "which", no_piper)
	result = synthesize("hola", model=_model(tmp_path), voice="v", cache_dir=tmp_path)
	assert result is None
	assert not cache_path(tmp_path, "hola", "v", "piper").exists()


def test_synthesize_returns_none_without_model(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr(shutil, "which", _find_piper)
	result = synthesize("hola", model=tmp_path / "missing.onnx", voice="v", cache_dir=tmp_path)
	assert result is None


def test_failed_synthesis_leaves_no_partial_wav(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	mock_run = Mock(side_effect=_failing_piper)
	monkeypatch.setattr(subprocess, "run", mock_run)
	monkeypatch.setattr(shutil, "which", _find_piper)
	result = synthesize("hola", model=_model(tmp_path), voice="v", cache_dir=tmp_path)
	assert result is None
	assert not cache_path(tmp_path, "hola", "v", "piper").exists()
	assert list((tmp_path / "audio").glob("*.wav")) == []
