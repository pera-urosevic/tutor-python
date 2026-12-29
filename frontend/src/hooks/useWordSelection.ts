import { useCallback, useState } from "react";
import {
	selectWord,
	type SelectRequest,
	type SelectResponse,
	type SentenceResponse,
	type StoryStateResponse,
} from "../api";
import type { WordSelection } from "../components/Reader";
import { useSequenceGuard } from "./useSequenceGuard";

interface UseWordSelectionOptions {
	sentences: SentenceResponse[];
	storyState: StoryStateResponse | null;
}

export interface WordSelectionHook {
	selected: WordSelection | null;
	inspectorResult: SelectResponse | null;
	isLookingUp: boolean;
	handleSelect: (sentence: number, token: number) => void;
	handleClearSelection: () => void;
}

function selectError(
	sentences: SentenceResponse[],
	sentence: number,
	token: number,
	direction: string,
): SelectResponse {
	const sentenceData = sentences.find((item) => item.index === sentence);
	return {
		idle_text: "Select a word",
		gloss: null,
		error: "Could not look up this word.",
		word_text: sentenceData?.tokens[token] ?? "",
		sentence_text: sentenceData?.text ?? "",
		lookup_link: null,
		sentence_lookup_link: null,
		direction,
		audio_url: null,
	};
}

export function useWordSelection({
	sentences,
	storyState,
}: UseWordSelectionOptions): WordSelectionHook {
	const [selected, setSelected] = useState<WordSelection | null>(null);
	const [inspectorResult, setInspectorResult] = useState<SelectResponse | null>(null);
	const [isLookingUp, setIsLookingUp] = useState(false);
	const { next: nextSequence, isStale } = useSequenceGuard();

	const handleClearSelection = useCallback(() => {
		nextSequence();
		setSelected(null);
		setInspectorResult(null);
		setIsLookingUp(false);
	}, [nextSequence]);

	const [previousStoryState, setPreviousStoryState] = useState(storyState);
	if (previousStoryState !== storyState) {
		setPreviousStoryState(storyState);
		handleClearSelection();
	}

	const handleSelect = useCallback(
		(sentence: number, token: number) => {
			const sequence = nextSequence();
			setSelected({ sentence, token });
			setIsLookingUp(true);
			const storyId = storyState?.selected_story_id ?? null;
			const request: SelectRequest =
				storyId !== null ? { sentence, token, story_id: storyId } : { sentence, token };
			selectWord(request)
				.then((result) => {
					if (isStale(sequence)) {
						return;
					}
					setInspectorResult(result);
					setIsLookingUp(false);
				})
				.catch(() => {
					if (isStale(sequence)) {
						return;
					}
					setInspectorResult(
						selectError(sentences, sentence, token, storyState?.direction ?? "ltr"),
					);
					setIsLookingUp(false);
				});
		},
		[sentences, storyState, isStale, nextSequence],
	);

	return { selected, inspectorResult, isLookingUp, handleSelect, handleClearSelection };
}
