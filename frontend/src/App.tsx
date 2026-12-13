import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
	deleteStory,
	fetchStory,
	regenerateStory,
	selectWord,
	uploadStory,
	type SelectRequest,
	type SelectResponse,
	type StoryStateResponse,
} from "./api";
import Reader, { type WordSelection } from "./components/Reader";
import Inspector from "./components/Inspector";
import StoryHeader from "./components/StoryHeader";
import TranslationPractice from "./components/TranslationPractice";

function isTextEntry(target: EventTarget | null): boolean {
	return (
		target instanceof HTMLElement &&
		(target.isContentEditable ||
			target.tagName === "INPUT" ||
			target.tagName === "TEXTAREA" ||
			target.tagName === "SELECT")
	);
}

export default function App() {
	const [storyState, setStoryState] = useState<StoryStateResponse | null>(null);
	const [selected, setSelected] = useState<WordSelection | null>(null);
	const [inspectorResult, setInspectorResult] = useState<SelectResponse | null>(null);
	const [isLookingUp, setIsLookingUp] = useState(false);
	const [pendingCount, setPendingCount] = useState(0);
	const selectSequenceRef = useRef(0);
	const storySequenceRef = useRef(0);

	const applyStoryState = useCallback((data: StoryStateResponse) => {
		selectSequenceRef.current += 1;
		setSelected(null);
		setInspectorResult(null);
		setIsLookingUp(false);
		setStoryState(data);
	}, []);

	const isGenerating = storyState?.state === "generating";
	const buttonsDisabled = pendingCount > 0 || isGenerating;

	useEffect(() => {
		let cancelled = false;
		storySequenceRef.current += 1;
		const sequence = storySequenceRef.current;
		fetchStory()
			.then((data) => {
				if (!cancelled && sequence === storySequenceRef.current) {
					applyStoryState(data);
				}
			})
			.catch(() => {
				if (!cancelled && sequence === storySequenceRef.current) {
					setStoryState(null);
				}
			});
		return () => {
			cancelled = true;
		};
	}, [applyStoryState]);

	useEffect(() => {
		if (!isGenerating) {
			return;
		}
		const intervalId = setInterval(() => {
			storySequenceRef.current += 1;
			const sequence = storySequenceRef.current;
			fetchStory()
				.then((data) => {
					if (sequence === storySequenceRef.current) {
						applyStoryState(data);
					}
				})
				.catch(() => {
					// Keep polling; the next tick retries the fetch.
				});
		}, 2000);
		return () => {
			clearInterval(intervalId);
			storySequenceRef.current += 1;
		};
	}, [isGenerating, applyStoryState]);

	const runStoryMutation = useCallback(
		async (request: () => Promise<StoryStateResponse>) => {
			storySequenceRef.current += 1;
			const sequence = storySequenceRef.current;
			setPendingCount((count) => count + 1);
			try {
				const data = await request();
				if (sequence === storySequenceRef.current) {
					applyStoryState(data);
				}
			} catch {
				// Keep the current state so the action can be tried again.
			} finally {
				setPendingCount((count) => count - 1);
			}
		},
		[applyStoryState],
	);

	const handleRetry = useCallback(async () => {
		if (pendingCount > 0 || isGenerating) {
			return;
		}
		await runStoryMutation(() => regenerateStory());
	}, [isGenerating, pendingCount, runStoryMutation]);

	const handleNewStory = useCallback(
		(topic: string) => {
			void runStoryMutation(() => regenerateStory(topic));
		},
		[runStoryMutation],
	);

	const handleUploadStory = useCallback(
		(file: File) => {
			void runStoryMutation(() => uploadStory(file));
		},
		[runStoryMutation],
	);

	const handleSelectStory = useCallback(
		(storyId: number) => {
			void runStoryMutation(() => fetchStory(storyId));
		},
		[runStoryMutation],
	);

	const handleRemoveStory = useCallback(
		(storyId: number) => {
			void runStoryMutation(() => deleteStory(storyId));
		},
		[runStoryMutation],
	);

	const sentences = storyState?.story?.sentences ?? [];
	const words = useMemo(
		() =>
			sentences.flatMap((sentence) =>
				sentence.tokens.map((_, token) => ({ sentence: sentence.index, token })),
			),
		[sentences],
	);

	const handleSelect = useCallback(
		(sentence: number, token: number) => {
			selectSequenceRef.current += 1;
			const sequence = selectSequenceRef.current;
			setSelected({ sentence, token });
			setIsLookingUp(true);
			const storyId = storyState?.selected_story_id ?? null;
			const request: SelectRequest =
				storyId !== null ? { sentence, token, story_id: storyId } : { sentence, token };
			selectWord(request)
				.then((result) => {
					if (sequence !== selectSequenceRef.current) {
						return;
					}
					setInspectorResult(result);
					setIsLookingUp(false);
				})
				.catch(() => {
					if (sequence !== selectSequenceRef.current) {
						return;
					}
					const sentenceData = sentences.find((item) => item.index === sentence);
					setInspectorResult({
						idle_text: "Select a word",
						gloss: null,
						error: "Could not look up this word.",
						word_text: sentenceData?.tokens[token] ?? "",
						sentence_text: sentenceData?.text ?? "",
						lookup_link: null,
						sentence_lookup_link: null,
						direction: storyState?.direction ?? "ltr",
					});
					setIsLookingUp(false);
				});
		},
		[sentences, storyState],
	);

	const handleClearSelection = useCallback(() => {
		selectSequenceRef.current += 1;
		setSelected(null);
		setInspectorResult(null);
		setIsLookingUp(false);
	}, []);

	useEffect(() => {
		const onKeyDown = (event: KeyboardEvent) => {
			if (isTextEntry(event.target)) {
				return;
			}
			if (words.length === 0) {
				return;
			}
			const index =
				selected === null
					? -1
					: words.findIndex(
							(word) => word.sentence === selected.sentence && word.token === selected.token,
						);
			if (event.key === "ArrowRight" || event.key === "n") {
				event.preventDefault();
				const word = words[(index + 1) % words.length];
				handleSelect(word.sentence, word.token);
			} else if (event.key === "ArrowLeft" || event.key === "p") {
				event.preventDefault();
				const word = index <= 0 ? words[words.length - 1] : words[index - 1];
				handleSelect(word.sentence, word.token);
			} else if (event.key === "Escape") {
				event.preventDefault();
				handleClearSelection();
			}
		};
		document.addEventListener("keydown", onKeyDown);
		return () => {
			document.removeEventListener("keydown", onKeyDown);
		};
	}, [words, selected, handleSelect, handleClearSelection]);

	if (storyState === null) {
		return (
			<main className="page">
				<p>Loading...</p>
			</main>
		);
	}

	return (
		<main className="page">
			<StoryHeader
				storyState={storyState}
				buttonsDisabled={buttonsDisabled}
				onNewStory={handleNewStory}
				onUploadStory={handleUploadStory}
				onSelectStory={handleSelectStory}
				onRemoveStory={handleRemoveStory}
			/>
			<div id="story">
				{storyState.upload_error !== null && storyState.story === null ? (
					<div className="story-upload-error" role="alert">
						<p className="upload-error-text">{storyState.upload_error}</p>
					</div>
				) : storyState.state === "generating" ? (
					<div className="generating">
						<p className="generating-text">Generating story...</p>
					</div>
				) : storyState.state === "error" ? (
					<div className="story-error" role="alert">
						<p className="story-error-text">Could not generate a story.</p>
						<button
							type="button"
							className="story-retry"
							disabled={buttonsDisabled}
							onClick={() => {
								void handleRetry();
							}}
						>
							Try again
						</button>
					</div>
				) : storyState.story !== null ? (
					<>
						{storyState.upload_error !== null ? (
							<p className="upload-error" role="alert">
								{storyState.upload_error}
							</p>
						) : null}
						<h1 className="story-title" dir={storyState.direction}>
							{storyState.story.title}
						</h1>
						<div className="layout">
							<Reader
								sentences={sentences}
								direction={storyState.direction}
								storyId={storyState.selected_story_id}
								selected={selected}
								onSelect={handleSelect}
							/>
							<Inspector result={inspectorResult} loading={isLookingUp} />
						</div>
						<TranslationPractice
							storyId={storyState.selected_story_id}
							disabled={buttonsDisabled}
						/>
					</>
				) : (
					<p>{storyState.state}</p>
				)}
			</div>
		</main>
	);
}
