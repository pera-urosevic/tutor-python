import asyncio
import logging
import runpy
import sqlite3
import tomllib
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from textual.binding import Binding
from textual.widgets import Static

from app.audio import PlaybackResult, cache_path
from app.config import Settings
from app.db import Database
from app.main import FAILED_STORY, GENERATING_STORY, LOADING_STORY, TutorApp
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.widgets.inspector import IDLE_TEXT, Inspector, ShowGloss
from app.widgets.reader import Reader

SAMPLE_STORY = StoryPayload(
	title="El gato",
	target_lang="es",
	native_lang="en",
	sentences=[
		SentencePayload(
			text="El gato duerme.",
			glosses=[
				WordGloss(surface="El", lemma="el", translation="the", pos="article"),
				WordGloss(
					surface="gato",
					lemma="gato",
					translation="cat",
					pos="noun",
					pronunciation="ˈɡa.to",
				),
				WordGloss(surface="duerme", lemma="dormir", translation="sleeps", pos="verb"),
			],
		),
		SentencePayload(
			text="La casa es grande.",
			glosses=[
				WordGloss(surface="La", lemma="el", translation="the", pos="article"),
				WordGloss(
					surface="casa",
					lemma="casa",
					translation="house",
					pos="noun",
					pronunciation="ˈka.sa",
				),
				WordGloss(surface="es", lemma="ser", translation="is", pos="verb"),
				WordGloss(surface="grande", lemma="grande", translation="big", pos="adjective"),
			],
		),
	],
)


def make_story() -> StoryPayload:
	return StoryPayload(
		title="Saludos",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(
				text="uno hola mundo",
				glosses=[
					WordGloss(
						surface="hola", lemma="hola", translation="hello", pos="interjection"
					),
				],
			),
		],
	)


def make_two_sentence_story() -> StoryPayload:
	return StoryPayload(
		title="Dos",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="uno hola", glosses=[]),
			SentencePayload(text="la casa, casa!", glosses=[]),
		],
	)


def make_settings(tmp_path: Path) -> Settings:
	return Settings(
		piper_model=str(tmp_path / "voice.onnx"),
		piper_voice="test-voice",
		db_path=str(tmp_path / "tutor.db"),
		cache_dir=str(tmp_path / "cache"),
	)


async def wait_for_workers(app: TutorApp) -> None:
	await asyncio.gather(*(worker.wait() for worker in app.workers))


def capture_workers(
	app: TutorApp,
	monkeypatch: pytest.MonkeyPatch,
	*,
	run: bool = False,
) -> list[dict[str, object]]:
	calls: list[dict[str, object]] = []

	def fake_run_worker(work: object, **kwargs: object) -> MagicMock:
		calls.append(kwargs)
		if run:
			assert callable(work)
			work()
		return MagicMock()

	monkeypatch.setattr(app, "run_worker", fake_run_worker)
	return calls


def binding_actions() -> dict[str, str]:
	actions: dict[str, str] = {}
	for binding in TutorApp.BINDINGS:
		if isinstance(binding, Binding):
			actions[binding.key] = binding.action
		else:
			actions[binding[0]] = binding[1]
	return actions


def capture_show_gloss(monkeypatch: pytest.MonkeyPatch) -> list[ShowGloss]:
	posted: list[ShowGloss] = []

	def record(_inspector: Inspector, message: ShowGloss) -> None:
		posted.append(message)

	monkeypatch.setattr(Inspector, "on_show_gloss", record)
	return posted


def capture_notify(app: TutorApp, monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
	notices: list[dict[str, object]] = []

	def record(message: str, **kwargs: object) -> None:
		notices.append({"message": message, **kwargs})

	monkeypatch.setattr(app, "notify", record)
	return notices


async def test_mounts_reader_and_inspector() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test():
		assert len(app.query(Reader)) == 1
		assert len(app.query(Inspector)) == 1


def test_bindings_are_keyboard_only() -> None:
	keys = set(binding_actions())
	assert {"q", "tab", "left", "right", "n", "p"} <= keys
	assert all(not key.startswith(("mouse", "click")) for key in keys)


def test_enter_is_bound_to_pronounce() -> None:
	assert binding_actions()["enter"] == "pronounce"


def test_s_is_bound_to_read_sentence() -> None:
	assert binding_actions()["s"] == "read_sentence"


def test_r_is_bound_to_regenerate_story() -> None:
	assert binding_actions()["r"] == "regenerate_story"


async def test_arrow_keys_move_reader_cursor() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test() as pilot:
		reader = app.query_one(Reader)
		assert reader.cursor == (0, 0)
		await pilot.press("right")
		assert reader.cursor == (0, 1)
		await pilot.press("left")
		assert reader.cursor == (0, 0)


async def test_n_and_p_move_reader_cursor() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test() as pilot:
		reader = app.query_one(Reader)
		await pilot.press("n")
		assert reader.cursor == (0, 1)
		await pilot.press("n")
		assert reader.cursor == (0, 2)
		await pilot.press("p")
		assert reader.cursor == (0, 1)


async def test_tab_focuses_inspector() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		await pilot.press("tab")
		await pilot.pause()
		assert app.focused is inspector


async def test_sample_story_renders_on_mount() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test():
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
		assert rendered == [sentence.text for sentence in SAMPLE_STORY.sentences]


async def test_mount_shows_latest_story_without_generating(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	stored = make_two_sentence_story()
	database = Database(Path(settings.db_path))
	database.save_story(stored)
	database.close()
	generate = MagicMock()
	monkeypatch.setattr("app.main.generate_story", generate)
	app = TutorApp(settings=settings)
	async with app.run_test() as pilot:
		await wait_for_workers(app)
		await pilot.pause()
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
	assert rendered == [sentence.text for sentence in stored.sentences]
	generate.assert_not_called()


async def test_startup_renders_loading_placeholder(monkeypatch: pytest.MonkeyPatch) -> None:
	app = TutorApp()
	capture_workers(app, monkeypatch)
	async with app.run_test():
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
		assert rendered == [LOADING_STORY]


async def test_generating_placeholder_replaces_loading_placeholder(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp()
	capture_workers(app, monkeypatch)
	async with app.run_test():
		app.show_generating()
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
		assert rendered == [GENERATING_STORY]


async def test_empty_database_generates_and_saves_story(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	generated = make_story()
	generate = MagicMock(return_value=generated)
	monkeypatch.setattr("app.main.generate_story", generate)
	app = TutorApp(settings=settings)
	async with app.run_test() as pilot:
		await wait_for_workers(app)
		await pilot.pause()
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
	assert rendered == [sentence.text for sentence in generated.sentences]
	generate.assert_called_once_with(settings)
	database = Database(Path(settings.db_path))
	try:
		assert database.latest_story() == generated
	finally:
		database.close()


async def test_empty_database_generation_failure_shows_retry_placeholder(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	monkeypatch.setattr(
		"app.main.generate_story",
		MagicMock(side_effect=RuntimeError("server down")),
	)
	app = TutorApp(settings=settings)
	async with app.run_test() as pilot:
		await wait_for_workers(app)
		await pilot.pause()
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
	assert rendered == [FAILED_STORY]


async def test_regenerate_generates_and_saves_fresh_story(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	previous = make_story()
	fresh = make_two_sentence_story()
	generate = MagicMock(return_value=fresh)
	monkeypatch.setattr("app.main.generate_story", generate)
	app = TutorApp(previous, settings=settings)
	async with app.run_test() as pilot:
		await pilot.press("r")
		await wait_for_workers(app)
		await pilot.pause()
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
	assert rendered == [sentence.text for sentence in fresh.sentences]
	generate.assert_called_once_with(settings)
	database = Database(Path(settings.db_path))
	try:
		assert database.latest_story() == fresh
	finally:
		database.close()


async def test_generation_failure_toasts_and_keeps_previous_story(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	previous = make_story()
	monkeypatch.setattr(
		"app.main.generate_story",
		MagicMock(side_effect=RuntimeError("server down")),
	)
	app = TutorApp(previous, settings=settings)
	async with app.run_test() as pilot:
		notices = capture_notify(app, monkeypatch)
		await pilot.press("r")
		await wait_for_workers(app)
		await pilot.pause()
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
	assert notices == [{"message": "Could not generate a story server down", "severity": "error"}]
	assert app.story == previous
	assert rendered == [sentence.text for sentence in previous.sentences]


async def test_selection_change_updates_inspector() -> None:
	app = TutorApp(make_story())
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		await pilot.press("right")
		await pilot.pause()
		assert "hello" in str(inspector.content)
		await pilot.press("right")
		await pilot.pause()
		assert IDLE_TEXT in str(inspector.content)


async def test_enter_posts_loading_then_gloss(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	async with app.run_test() as pilot:
		await pilot.press("right")
		await pilot.pause()
		posted = capture_show_gloss(monkeypatch)
		await pilot.press("enter")
		await wait_for_workers(app)
		await pilot.pause()
	assert [message.loading for message in posted] == [True, False]
	resolved = posted[1]
	assert resolved.gloss is not None
	assert resolved.gloss.translation == "hello"


async def test_enter_looks_up_missing_gloss(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	app = TutorApp(make_story(), settings=settings)
	gloss = WordGloss(surface="uno", lemma="uno", translation="one", pos="numeral")
	lookup = MagicMock(return_value=gloss)
	monkeypatch.setattr("app.main.lookup_gloss", lookup)
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		await pilot.press("enter")
		await wait_for_workers(app)
		await pilot.pause()
		assert "one" in str(inspector.content)
	lookup.assert_called_once()
	args = lookup.call_args.args
	assert args[0] == settings
	assert args[1].path == Path(settings.db_path)
	assert args[2:] == ("uno hola mundo", "uno")


async def test_enter_posts_error_when_lookup_fails(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	monkeypatch.setattr("app.main.lookup_gloss", MagicMock(return_value=None))
	async with app.run_test() as pilot:
		posted = capture_show_gloss(monkeypatch)
		await pilot.press("enter")
		await wait_for_workers(app)
		await pilot.pause()
	assert [message.loading for message in posted] == [True, False]
	assert posted[1].error is not None


async def test_enter_synthesizes_and_plays_word(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	app = TutorApp(make_story(), settings=settings)
	wav = tmp_path / "hola.wav"
	synthesize = MagicMock(return_value=wav)
	play = MagicMock()
	monkeypatch.setattr("app.main.synthesize", synthesize)
	monkeypatch.setattr("app.main.play", play)
	async with app.run_test() as pilot:
		await pilot.press("right")
		await pilot.press("enter")
		await wait_for_workers(app)
	synthesize.assert_called_once_with(
		"hola",
		model=settings.piper_model,
		voice=settings.piper_voice,
		cache_dir=settings.cache_dir,
	)
	play.assert_called_once_with(wav)


async def test_enter_does_nothing_without_a_sentence(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	empty_story = StoryPayload(title="Vacío", target_lang="es", native_lang="en", sentences=[])
	app = TutorApp(empty_story, settings=make_settings(tmp_path))
	lookup = MagicMock()
	synthesize = MagicMock()
	monkeypatch.setattr("app.main.lookup_gloss", lookup)
	monkeypatch.setattr("app.main.synthesize", synthesize)
	async with app.run_test() as pilot:
		await pilot.press("enter")
		await wait_for_workers(app)
	lookup.assert_not_called()
	synthesize.assert_not_called()


async def test_pronounce_worker_is_exclusive(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	async with app.run_test():
		calls: list[dict[str, object]] = []

		def fake_run_worker(work: object, **kwargs: object) -> MagicMock:
			calls.append(kwargs)
			return MagicMock()

		with monkeypatch.context() as patch:
			patch.setattr(app, "run_worker", fake_run_worker)
			app.action_pronounce()
	assert calls[0]["exclusive"] is True
	assert calls[0]["thread"] is True


async def test_read_sentence_sends_full_sentence_text(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	app = TutorApp(make_story(), settings=settings)
	wav = tmp_path / "sentence.wav"
	synthesize = MagicMock(return_value=wav)
	play = MagicMock()
	monkeypatch.setattr("app.main.synthesize", synthesize)
	monkeypatch.setattr("app.main.play", play)
	async with app.run_test() as pilot:
		await pilot.press("s")
		await wait_for_workers(app)
	synthesize.assert_called_once_with(
		"uno hola mundo",
		model=settings.piper_model,
		voice=settings.piper_voice,
		cache_dir=settings.cache_dir,
	)
	play.assert_called_once_with(wav)


async def test_read_sentence_shares_exclusive_worker(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	async with app.run_test():
		calls: list[dict[str, object]] = []

		def fake_run_worker(work: object, **kwargs: object) -> MagicMock:
			calls.append(kwargs)
			return MagicMock()

		with monkeypatch.context() as patch:
			patch.setattr(app, "run_worker", fake_run_worker)
			app.action_read_sentence()
			app.action_read_sentence()
			app.action_pronounce()
	assert [call["group"] for call in calls] == ["speak", "speak", "speak"]
	assert all(call["exclusive"] is True for call in calls)
	assert all(call["thread"] is True for call in calls)


async def test_read_sentence_toasts_when_audio_unavailable(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	monkeypatch.setattr("app.main.synthesize", MagicMock(return_value=None))
	monkeypatch.setattr("app.main.playback_available", MagicMock(return_value=True))
	notices: list[dict[str, object]] = []

	def record(message: str, **kwargs: object) -> None:
		notices.append({"message": message, **kwargs})

	monkeypatch.setattr(app, "notify", record)
	async with app.run_test() as pilot:
		await pilot.press("s")
		await wait_for_workers(app)
	assert notices == [{"message": "Audio unavailable", "severity": "warning"}]


async def test_cursor_move_starts_prefetch_worker(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_two_sentence_story(), settings=make_settings(tmp_path))
	async with app.run_test():
		calls = capture_workers(app, monkeypatch)
		app.action_cursor_next()
	assert calls[0]["group"] == "prefetch"
	assert calls[0]["thread"] is True


async def test_prefetch_skips_cached_words(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	settings = make_settings(tmp_path)
	app = TutorApp(make_two_sentence_story(), settings=settings)
	cached = cache_path(settings.cache_dir, "la", settings.piper_voice, "piper")
	cached.parent.mkdir(parents=True)
	cached.touch()
	synthesize = MagicMock()
	monkeypatch.setattr("app.main.synthesize", synthesize)
	async with app.run_test():
		capture_workers(app, monkeypatch, run=True)
		app.action_cursor_next()
	synthesize.assert_called_once_with(
		"casa",
		model=settings.piper_model,
		voice=settings.piper_voice,
		cache_dir=settings.cache_dir,
	)


async def test_prefetch_uses_own_worker_group(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_two_sentence_story(), settings=make_settings(tmp_path))
	async with app.run_test():
		calls = capture_workers(app, monkeypatch)
		app.action_cursor_next()
		app.action_pronounce()
	groups = [call["group"] for call in calls]
	assert groups == ["prefetch", "speak"]


async def test_prefetch_swallows_errors(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_two_sentence_story(), settings=make_settings(tmp_path))
	synthesize = MagicMock(side_effect=RuntimeError("boom"))
	monkeypatch.setattr("app.main.synthesize", synthesize)
	async with app.run_test():
		capture_workers(app, monkeypatch, run=True)
		app.action_cursor_next()
	synthesize.assert_called_once()


async def test_llm_error_shows_toast_and_retry_hint(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	monkeypatch.setattr("app.main.lookup_gloss", MagicMock(side_effect=RuntimeError("server down")))
	async with app.run_test() as pilot:
		notices = capture_notify(app, monkeypatch)
		posted = capture_show_gloss(monkeypatch)
		await pilot.press("enter")
		await wait_for_workers(app)
		await pilot.pause()
		assert notices == [
			{
				"message": "Could not gloss 'uno'. Press Enter to retry.",
				"severity": "error",
			}
		]
		error = posted[-1].error
		assert error is not None
		assert "retry" in error.lower()
		await pilot.press("right")
		assert app.reader.cursor == (0, 1)


async def test_playback_failure_shows_toast_and_navigation_continues(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	monkeypatch.setattr("app.main.synthesize", MagicMock(return_value=tmp_path / "word.wav"))
	monkeypatch.setattr("app.main.play", MagicMock(return_value=PlaybackResult.FAILED))
	async with app.run_test() as pilot:
		notices = capture_notify(app, monkeypatch)
		await pilot.press("s")
		await wait_for_workers(app)
		assert {"message": "Playback failed", "severity": "warning"} in notices
		await pilot.press("right")
		assert app.reader.cursor == (0, 1)


async def test_no_audio_backend_starts_in_silent_mode(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	monkeypatch.setattr("app.main.playback_available", MagicMock(return_value=False))
	app = TutorApp(SAMPLE_STORY)
	notices = capture_notify(app, monkeypatch)
	async with app.run_test():
		pass
	assert notices == [
		{"message": "Silent mode: no audio backend available", "severity": "warning"}
	]


async def test_no_backend_playback_shows_silent_mode_toast(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	monkeypatch.setattr("app.main.playback_available", MagicMock(return_value=True))
	monkeypatch.setattr("app.main.synthesize", MagicMock(return_value=tmp_path / "word.wav"))
	monkeypatch.setattr("app.main.play", MagicMock(return_value=PlaybackResult.NO_BACKEND))
	async with app.run_test() as pilot:
		notices = capture_notify(app, monkeypatch)
		await pilot.press("s")
		await wait_for_workers(app)
	assert {"message": "Silent mode: no audio backend available", "severity": "warning"} in notices


async def test_sqlite_error_is_logged_and_does_not_escape(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
	caplog: pytest.LogCaptureFixture,
) -> None:
	app = TutorApp(make_story(), settings=make_settings(tmp_path))
	monkeypatch.setattr(
		"app.main.lookup_gloss",
		MagicMock(side_effect=sqlite3.OperationalError("database is locked")),
	)
	async with app.run_test() as pilot:
		notices = capture_notify(app, monkeypatch)
		with caplog.at_level(logging.ERROR, logger="app.main"):
			await pilot.press("enter")
			await wait_for_workers(app)
			await pilot.pause()
	assert "database is locked" in caplog.text
	assert notices


def test_main_module_calls_main() -> None:
	with patch("app.main.main") as main:
		runpy.run_module("app.__main__", run_name="__main__")
	main.assert_called_once_with()


def test_tutor_script_is_declared() -> None:
	pyproject_path = Path(__file__).resolve().parents[1] / "pyproject.toml"
	pyproject = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
	assert pyproject["project"]["scripts"]["tutor"] == "app.main:main"
