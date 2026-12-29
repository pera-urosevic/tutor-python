import logging
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

TTS_TIMEOUT_SECONDS = 30


def synthesize_sentence(text: str, lang: str, voice: str) -> bytes | None:
	"""Run the local `tts` command and return the synthesized .ogg bytes."""
	with tempfile.TemporaryDirectory() as directory:
		output = Path(directory) / "speech.ogg"
		command = ["tts", "--write", str(output), text, lang, voice]
		try:
			result = subprocess.run(
				command,
				capture_output=True,
				timeout=TTS_TIMEOUT_SECONDS,
				check=False,
			)
		except FileNotFoundError:
			logger.exception("tts executable was not found")
			return None
		except subprocess.TimeoutExpired:
			logger.exception("tts timed out after %s seconds", TTS_TIMEOUT_SECONDS)
			return None
		except OSError:
			logger.exception("Failed to run tts")
			return None
		if result.returncode != 0:
			logger.error("tts exited with status %s", result.returncode)
			return None
		if not output.is_file():
			logger.error("tts did not write an output file")
			return None
		return output.read_bytes()
