import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { SentenceResponse } from "../api";
import Reader, { type WordSelection } from "./Reader";

const sentences: SentenceResponse[] = [
	{ index: 0, text: "Bonjour monde.", tokens: ["Bonjour", "monde", "."] },
	{ index: 1, text: "Au revoir.", tokens: ["Au", "revoir", "."] },
];

interface ReaderProps {
	storyId: number | null;
	selected: WordSelection | null;
	onSelect: (sentence: number, token: number) => void;
}

function renderReader({ storyId = 1, selected = null, onSelect = () => {} }: Partial<ReaderProps> = {}) {
	return render(
		<Reader
			sentences={sentences}
			direction="ltr"
			storyId={storyId}
			selected={selected}
			onSelect={onSelect}
		/>,
	);
}

describe("Reader", () => {
	afterEach(() => {
		cleanup();
	});

	it("selects a word on click", () => {
		const onSelect = vi.fn();
		renderReader({ onSelect });

		fireEvent.click(screen.getByText("monde"));

		expect(onSelect).toHaveBeenCalledWith(0, 1);
	});

	it("selects a word with Enter", () => {
		const onSelect = vi.fn();
		renderReader({ onSelect });

		fireEvent.keyDown(screen.getByText("monde"), { key: "Enter" });

		expect(onSelect).toHaveBeenCalledWith(0, 1);
	});

	it("selects a word with Space and prevents the default scroll", () => {
		const onSelect = vi.fn();
		renderReader({ onSelect });

		const notPrevented = fireEvent.keyDown(screen.getByText("monde"), { key: " " });

		expect(notPrevented).toBe(false);
		expect(onSelect).toHaveBeenCalledWith(0, 1);
	});

	it("ignores keys other than Enter and Space", () => {
		const onSelect = vi.fn();
		renderReader({ onSelect });

		fireEvent.keyDown(screen.getByText("monde"), { key: "a" });

		expect(onSelect).not.toHaveBeenCalled();
	});

	it("exposes each word as a keyboard-operable button", () => {
		renderReader();

		const word = screen.getByText("monde");
		expect(word).toHaveAttribute("role", "button");
		expect(word).toHaveAttribute("tabindex", "0");
		expect(word).toHaveAttribute("id", "word-0-1");
		expect(word).toHaveAttribute("data-sentence", "0");
		expect(word).toHaveAttribute("data-token", "1");
	});

	it("marks the selected word with aria-pressed matching the selected class", () => {
		const { rerender } = renderReader({ selected: null });

		expect(screen.getByText("monde")).toHaveAttribute("aria-pressed", "false");
		expect(screen.getByText("monde")).not.toHaveClass("selected");

		rerender(
			<Reader
				sentences={sentences}
				direction="ltr"
				storyId={1}
				selected={{ sentence: 0, token: 1 }}
				onSelect={() => {}}
			/>,
		);

		expect(screen.getByText("monde")).toHaveAttribute("aria-pressed", "true");
		expect(screen.getByText("monde")).toHaveClass("selected");
		expect(screen.getByText("Bonjour")).toHaveAttribute("aria-pressed", "false");
	});

	it("renders data-story only when a story is selected", () => {
		const { rerender } = renderReader({ storyId: 7 });

		expect(screen.getByText("monde")).toHaveAttribute("data-story", "7");

		rerender(
			<Reader
				sentences={sentences}
				direction="ltr"
				storyId={null}
				selected={null}
				onSelect={() => {}}
			/>,
		);

		expect(screen.getByText("monde")).not.toHaveAttribute("data-story");
	});
});
