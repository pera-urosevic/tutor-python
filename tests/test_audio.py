import importlib
import shutil
import subprocess
import wave
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from app.audio import (
	PlaybackResult,
	cache_key,
	cache_path,
	play,
	play_wav,
	playback_available,
	read_wav,
	sounddevice_available,
	synthesize,
)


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


def _find_mpv(_: str) -> str | None:
	return "/usr/bin/mpv"


def _no_player(_: str) -> str | None:
	return None


def _write_wav(path: Path, samples: list[int], sample_rate: int = 8000) -> None:
	with wave.open(str(path), "wb") as wav_file:
		wav_file.setnchannels(1)
		wav_file.setsampwidth(2)
		wav_file.setframerate(sample_rate)
		wav_file.writeframes(np.array(samples, dtype="<i2").tobytes())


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


def test_read_wav_returns_normalized_samples(tmp_path: Path) -> None:
	path = tmp_path / "tone.wav"
	_write_wav(path, [0, 16384, -16384, 32767, -32768])
	samples, sample_rate = read_wav(path)
	assert sample_rate == 8000
	expected = np.array([0.0, 0.5, -0.5, 32767 / 32768, -1.0], dtype=np.float32)
	np.testing.assert_allclose(samples, expected.reshape(-1, 1))


def test_play_wav_plays_and_waits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	path = tmp_path / "tone.wav"
	_write_wav(path, [0, 16384])
	fake = Mock()
	monkeypatch.setattr(importlib, "import_module", Mock(return_value=fake))
	assert play_wav(path) is True
	fake.play.assert_called_once()
	fake.wait.assert_called_once()
	assert fake.play.call_args is not None
	samples, sample_rate = fake.play.call_args.args
	assert sample_rate == 8000
	assert samples.shape == (2, 1)


def test_sounddevice_available_false_without_portaudio(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setattr(
		importlib,
		"import_module",
		Mock(side_effect=OSError("PortAudio library not found")),
	)
	assert sounddevice_available() is False


def test_playback_available_with_sounddevice(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr("app.audio.sounddevice_available", lambda: True)
	monkeypatch.setattr(shutil, "which", _no_player)
	assert playback_available() is True


def test_playback_available_falls_back_to_mpv(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr("app.audio.sounddevice_available", lambda: False)
	monkeypatch.setattr(shutil, "which", _find_mpv)
	assert playback_available() is True


def test_playback_available_false_without_backends(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setattr("app.audio.sounddevice_available", lambda: False)
	monkeypatch.setattr(shutil, "which", _no_player)
	assert playback_available() is False


def test_playback_result_members() -> None:
	assert {member.name for member in PlaybackResult} == {"PLAYED", "NO_BACKEND", "FAILED"}


def test_play_uses_sounddevice_when_available(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	path = tmp_path / "tone.wav"
	_write_wav(path, [0, 16384])
	fake = Mock()
	mock_run = Mock()
	monkeypatch.setattr(importlib, "import_module", Mock(return_value=fake))
	monkeypatch.setattr(subprocess, "run", mock_run)
	assert play(path) is PlaybackResult.PLAYED
	fake.play.assert_called_once()
	mock_run.assert_not_called()


def test_play_falls_back_to_mpv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	path = tmp_path / "tone.wav"
	_write_wav(path, [0, 16384])
	monkeypatch.setattr(importlib, "import_module", Mock(side_effect=OSError("no PortAudio")))
	monkeypatch.setattr(shutil, "which", _find_mpv)
	mock_run = Mock(return_value=Mock(returncode=0))
	monkeypatch.setattr(subprocess, "run", mock_run)
	assert play(path) is PlaybackResult.PLAYED
	assert mock_run.call_args is not None
	command: list[str] = mock_run.call_args.args[0]
	assert command == ["/usr/bin/mpv", "--no-video", str(path)]


def test_play_returns_no_backend_without_players(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	path = tmp_path / "tone.wav"
	_write_wav(path, [0, 16384])
	monkeypatch.setattr(importlib, "import_module", Mock(side_effect=ImportError("no module")))
	monkeypatch.setattr(shutil, "which", _no_player)
	assert play(path) is PlaybackResult.NO_BACKEND


def test_play_returns_failed_when_sounddevice_raises(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	path = tmp_path / "tone.wav"
	_write_wav(path, [0, 16384])
	fake = Mock()
	fake.play.side_effect = RuntimeError("boom")
	monkeypatch.setattr(importlib, "import_module", Mock(return_value=fake))
	assert play(path) is PlaybackResult.FAILED


def test_play_returns_failed_when_mpv_fails(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	path = tmp_path / "tone.wav"
	_write_wav(path, [0, 16384])
	monkeypatch.setattr(importlib, "import_module", Mock(side_effect=ImportError("no module")))
	monkeypatch.setattr(shutil, "which", _find_mpv)
	monkeypatch.setattr(subprocess, "run", Mock(return_value=Mock(returncode=1)))
	assert play(path) is PlaybackResult.FAILED
