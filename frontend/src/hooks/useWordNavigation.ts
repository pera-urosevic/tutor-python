import { useEffect } from "react";
import type { WordSelection } from "../components/Reader";

interface Word {
	sentence: number;
	token: number;
}

interface UseWordNavigationOptions {
	words: Word[];
	selected: WordSelection | null;
	onSelect: (sentence: number, token: number) => void;
	onClearSelection: () => void;
}

function isTextEntry(target: EventTarget | null): boolean {
	return (
		target instanceof HTMLElement &&
		(target.isContentEditable ||
			target.tagName === "INPUT" ||
			target.tagName === "TEXTAREA" ||
			target.tagName === "SELECT")
	);
}

export function useWordNavigation({
	words,
	selected,
	onSelect,
	onClearSelection,
}: UseWordNavigationOptions): void {
	useEffect(() => {
		const onKeyDown = (event: KeyboardEvent) => {
			if (isTextEntry(event.target)) {
				return;
			}
			if (event.ctrlKey || event.metaKey || event.altKey) {
				return;
			}
			if (event.key === "Escape") {
				event.preventDefault();
				onClearSelection();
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
				onSelect(word.sentence, word.token);
			} else if (event.key === "ArrowLeft" || event.key === "p") {
				event.preventDefault();
				const word = index <= 0 ? words[words.length - 1] : words[index - 1];
				onSelect(word.sentence, word.token);
			}
		};
		document.addEventListener("keydown", onKeyDown);
		return () => {
			document.removeEventListener("keydown", onKeyDown);
		};
	}, [words, selected, onSelect, onClearSelection]);
}
