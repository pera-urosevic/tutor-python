import logging
from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.message import Message

from app.audio import PlaybackResult, cache_path, play, playback_available, synthesize
from app.chains import generate_story, lookup_gloss
from app.config import Settings, load_config
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.text import normalize, tokenize
from app.widgets.inspector import IDLE_TEXT, Inspector, ShowGloss
from app.widgets.reader import Reader

logger = logging.getLogger(__name__)

EMPTY_STORY = StoryPayload(title="", target_lang="", native_lang="", sentences=[])
LOADING_STORY = "Loading story..."
GENERATING_STORY = "Generating story..."
FAILED_STORY = "Could not generate a story. Press r to retry."


class StoryReady(Message):
	"""A story is ready to be shown, loaded from SQLite or freshly generated."""

	def __init__(self, story: StoryPayload) -> None:
		super().__init__()
		self.story = story


def _find_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	surface = normalize(token)
	for gloss in sentence.glosses:
		if gloss.normalized_surface == surface:
			return gloss
	return None


class FocusableInspector(Inspector):
	"""Inspector that can receive keyboard focus."""

	can_focus = True


class TutorApp(App[None]):
	"""TUI shell pairing the story reader with the word inspector."""

	CSS = """
	#reader {
		width: 2fr;
	}
	#inspector {
		width: 1fr;
	}
	"""

	BINDINGS = [
		Binding("q", "quit", "Quit"),
		Binding("tab", "focus_inspector", "Inspector", priority=True),
		Binding("left", "cursor_prev", "Previous word", priority=True),
		Binding("right", "cursor_next", "Next word", priority=True),
		Binding("n", "cursor_next", "Next word", priority=True),
		Binding("p", "cursor_prev", "Previous word", priority=True),
		Binding("enter", "pronounce", "Pronounce"),
		Binding("s", "read_sentence", "Read sentence"),
		Binding("r", "regenerate_story", "New story"),
	]

	def __init__(
		self,
		story: StoryPayload | None = None,
		*,
		settings: Settings | None = None,
	) -> None:
		super().__init__()
		self.story = story if story is not None else EMPTY_STORY
		self._load_on_mount = story is None
		self.settings = settings if settings is not None else Settings()

	def compose(self) -> ComposeResult:
		placeholder = LOADING_STORY if self._load_on_mount else None
		with Horizontal():
			yield Reader(self.story, id="reader", placeholder=placeholder)
			yield FocusableInspector(id="inspector")

	def on_mount(self) -> None:
		if not playback_available():
			self.notify("Silent mode: no audio backend available", severity="warning")
		if self._load_on_mount:
			self._load_or_generate()

	async def on_story_ready(self, message: StoryReady) -> None:
		self.story = message.story
		self._load_on_mount = False
		inspector = self.inspector
		await self.reader.remove()
		await self.query_one(Horizontal).mount(Reader(self.story, id="reader"), before=inspector)
		inspector.update(IDLE_TEXT)

	def action_regenerate_story(self) -> None:
		self._regenerate()

	@work(thread=True, exclusive=True, group="story")
	def _load_or_generate(self) -> None:
		try:
			db = self._open_database()
			try:
				story = db.latest_story()
			finally:
				db.close()
		except Exception as e:
			logger.exception("Could not load the startup story")
			self.notify(f"Could not load the story {e}", severity="error")
			return
		if story is None:
			self.call_from_thread(self.show_generating)
			story = self._generate_and_save()
			if story is None:
				self.call_from_thread(self.show_generation_failed)
		if story is not None:
			self.post_message(StoryReady(story))

	def show_generating(self) -> None:
		self.reader.show_placeholder(GENERATING_STORY)

	def show_generation_failed(self) -> None:
		self.reader.show_placeholder(FAILED_STORY)

	@work(thread=True, exclusive=True, group="story")
	def _regenerate(self) -> None:
		story = self._generate_and_save()
		if story is not None:
			self.post_message(StoryReady(story))

	def _generate_and_save(self) -> StoryPayload | None:
		try:
			story = generate_story(self.settings)
		except Exception as e:
			logger.exception("Story generation failed")
			self.notify(f"Could not generate a story {e}", severity="error")
			return None
		try:
			db = self._open_database()
			try:
				db.save_story(story)
			finally:
				db.close()
		except Exception as e:
			logger.exception("Could not save the generated story")
			self.notify(f"Could not save the story {e}", severity="error")
		return story

	@property
	def reader(self) -> Reader:
		return self.query_one(Reader)

	@property
	def inspector(self) -> Inspector:
		return self.query_one(Inspector)

	def action_focus_inspector(self) -> None:
		self.inspector.focus()

	def action_cursor_next(self) -> None:
		self.reader.move_next()
		self._sync_inspector()
		self._prefetch_next_sentence()

	def action_cursor_prev(self) -> None:
		self.reader.move_prev()
		self._sync_inspector()
		self._prefetch_next_sentence()

	def action_pronounce(self) -> None:
		sentence = self.reader.selected_sentence
		token = self.reader.selected_token
		if sentence is None or token is None:
			return
		self._pronounce(sentence, token)

	def action_read_sentence(self) -> None:
		sentence = self.reader.selected_sentence
		if sentence is None:
			return
		self._read_sentence(sentence.text)

	def _prefetch_next_sentence(self) -> None:
		index = self.reader.sentence_index + 1
		if 0 <= index < len(self.story.sentences):
			self._prefetch(self.story.sentences[index])

	@work(thread=True, exclusive=True, group="prefetch")
	def _prefetch(self, sentence: SentencePayload) -> None:
		try:
			words = dict.fromkeys(normalize(token) for token in tokenize(sentence.text))
			for word in words:
				if not word:
					continue
				cached = cache_path(
					self.settings.cache_dir, word, self.settings.piper_voice, "piper"
				)
				if cached.is_file():
					continue
				synthesize(
					word,
					model=self.settings.piper_model,
					voice=self.settings.piper_voice,
					cache_dir=self.settings.cache_dir,
				)
		except Exception:
			logger.exception("Prefetch failed for %r", sentence.text)

	@work(thread=True, exclusive=True, group="speak")
	def _pronounce(self, sentence: SentencePayload, token: str) -> None:
		inspector = self.inspector
		inspector.post_message(ShowGloss(loading=True))
		try:
			gloss = _find_gloss(sentence, token)
			if gloss is None:
				gloss = self._lookup_gloss(sentence, token)
		except Exception:
			logger.exception("Gloss lookup failed for %r", token)
			gloss = None
		if gloss is None:
			error = f"Could not gloss {token!r}. Press Enter to retry."
			self.notify(error, severity="error")
			inspector.post_message(ShowGloss(error=error))
			return
		inspector.post_message(ShowGloss(gloss))
		self._speak(normalize(token))

	@work(thread=True, exclusive=True, group="speak")
	def _read_sentence(self, text: str) -> None:
		self._speak(text)

	def _open_database(self) -> Database:
		path = Path(self.settings.db_path).expanduser()
		path.parent.mkdir(parents=True, exist_ok=True)
		return Database(path)

	def _lookup_gloss(self, sentence: SentencePayload, token: str) -> WordGloss | None:
		# SQLite connections are thread-bound, so the worker opens its own.
		db = self._open_database()
		try:
			return lookup_gloss(self.settings, db, sentence.text, token)
		finally:
			db.close()

	def _speak(self, text: str) -> None:
		try:
			path = synthesize(
				text,
				model=self.settings.piper_model,
				voice=self.settings.piper_voice,
				cache_dir=self.settings.cache_dir,
			)
		except Exception:
			logger.exception("Speech synthesis failed for %r", text)
			self.notify("Text-to-speech failed", severity="warning")
			return
		if path is None:
			self.notify("Audio unavailable", severity="warning")
			return
		try:
			result = play(path)
		except Exception:
			logger.exception("Playback failed for %s", path)
			self.notify("Playback failed", severity="warning")
			return
		if result is PlaybackResult.NO_BACKEND:
			self.notify("Silent mode: no audio backend available", severity="warning")
		elif result is PlaybackResult.FAILED:
			self.notify("Playback failed", severity="warning")

	def _sync_inspector(self) -> None:
		gloss = self._selected_gloss()
		if gloss is None:
			self.inspector.update(IDLE_TEXT)
		else:
			self.inspector.post_message(ShowGloss(gloss))

	def _selected_gloss(self) -> WordGloss | None:
		sentence = self.reader.selected_sentence
		token = self.reader.selected_token
		if sentence is None or token is None:
			return None
		return _find_gloss(sentence, token)


def main() -> None:
	TutorApp(settings=load_config()).run()


if __name__ == "__main__":
	main()
