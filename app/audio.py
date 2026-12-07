import hashlib
import importlib
import os
import shutil
import subprocess
import tempfile
import wave
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray


def cache_key(text: str, voice: str, engine: str) -> str:
	return hashlib.sha256(f"{text}|{voice}|{engine}".encode()).hexdigest()


def cache_path(cache_dir: str | Path, text: str, voice: str, engine: str) -> Path:
	return Path(cache_dir) / "audio" / f"{cache_key(text, voice, engine)}.wav"


def synthesize(
	text: str,
	*,
	model: str | Path,
	voice: str,
	cache_dir: str | Path,
	engine: str = "piper",
	piper_binary: str = "piper",
) -> Path | None:
	output = cache_path(cache_dir, text, voice, engine)
	if output.is_file():
		return output
	model_path = Path(model).expanduser()
	if shutil.which(piper_binary) is None or not model_path.is_file():
		return None
	output.parent.mkdir(parents=True, exist_ok=True)
	descriptor, temp_name = tempfile.mkstemp(
		dir=output.parent, prefix=f"{output.stem}-", suffix=".wav"
	)
	os.close(descriptor)
	temp_path = Path(temp_name)
	try:
		result = subprocess.run(
			[piper_binary, "--model", str(model_path), "--output_file", str(temp_path)],
			input=text,
			capture_output=True,
			text=True,
			check=False,
		)
		if result.returncode != 0:
			return None
		temp_path.replace(output)
	except OSError:
		return None
	finally:
		temp_path.unlink(missing_ok=True)
	return output


def read_wav(path: str | Path) -> tuple[NDArray[np.float32], int]:
	with wave.open(str(path), "rb") as wav_file:
		channels = wav_file.getnchannels()
		sample_width = wav_file.getsampwidth()
		sample_rate = wav_file.getframerate()
		frames = wav_file.readframes(wav_file.getnframes())
	if sample_width == 1:
		samples = (np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
	elif sample_width == 2:
		samples = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
	elif sample_width == 4:
		samples = np.frombuffer(frames, dtype="<i4").astype(np.float32) / 2147483648.0
	else:
		raise ValueError(f"Unsupported WAV sample width: {sample_width}")
	return samples.reshape(-1, channels), sample_rate


def _load_sounddevice() -> Any | None:
	try:
		return importlib.import_module("sounddevice")
	except ImportError, OSError:
		return None


def sounddevice_available() -> bool:
	return _load_sounddevice() is not None


def mpv_available() -> bool:
	return shutil.which("mpv") is not None


def playback_available() -> bool:
	"""Whether any audio backend (sounddevice or mpv) can play sound."""
	return sounddevice_available() or mpv_available()


def play_wav(path: str | Path) -> bool:
	sounddevice = _load_sounddevice()
	if sounddevice is None:
		return False
	samples, sample_rate = read_wav(path)
	sounddevice.play(samples, sample_rate)
	sounddevice.wait()
	return True


class PlaybackResult(Enum):
	PLAYED = "played"
	NO_BACKEND = "no_backend"
	FAILED = "failed"


def play(path: str | Path) -> PlaybackResult:
	try:
		played = play_wav(path)
	except Exception:
		return PlaybackResult.FAILED
	if played:
		return PlaybackResult.PLAYED
	mpv = shutil.which("mpv")
	if mpv is None:
		return PlaybackResult.NO_BACKEND
	try:
		result = subprocess.run([mpv, "--no-video", str(path)], check=False)
	except OSError:
		return PlaybackResult.FAILED
	if result.returncode != 0:
		return PlaybackResult.FAILED
	return PlaybackResult.PLAYED
