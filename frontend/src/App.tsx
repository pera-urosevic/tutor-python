import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
	fetchStory,
	selectWord,
	type SelectRequest,
	type SelectResponse,
	type StoryStateResponse,
} from "./api";
import Reader, { type WordSelection } from "./components/Reader";
import Inspector from "./components/Inspector";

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
	const selectSequenceRef = useRef(0);

	useEffect(() => {
		let cancelled = false;
		fetchStory()
			.then((data) => {
				if (!cancelled) {
					setStoryState(data);
				}
			})
			.catch(() => {
				if (!cancelled) {
					setStoryState(null);
				}
			});
		return () => {
			cancelled = true;
		};
	}, []);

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

	if (storyState.story === null) {
		return (
			<main className="page">
				<p>{storyState.state}</p>
			</main>
		);
	}

	return (
		<main className="page">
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
		</main>
	);
}
