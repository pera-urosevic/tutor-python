import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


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
