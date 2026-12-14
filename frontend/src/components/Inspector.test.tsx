import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { SelectResponse } from "../api";
import Inspector from "./Inspector";

function selectResponse(overrides: Partial<SelectResponse> = {}): SelectResponse {
	return {
		idle_text: "Select a word",
		gloss: {
			surface: "monde",
			lemma: "monde",
			translation: "world",
			pos: "noun",
			pronunciation: null,
		},
		error: null,
		word_text: "monde",
		sentence_text: "Bonjour monde.",
		lookup_link: "https://example.test/lookup/monde",
		sentence_lookup_link: "https://example.test/lookup/Bonjour%20monde.",
		direction: "ltr",
		...overrides,
	};
}

describe("Inspector", () => {
	afterEach(() => {
		cleanup();
	});

	it("renders the idle prompt when there is no result", () => {
		const { container } = render(<Inspector result={null} loading={false} />);

		expect(container.querySelector("#inspector")).toHaveClass("inspector");
		expect(container.querySelector(".inspector-idle")).toHaveTextContent("Select a word");
	});

	it("renders the idle text when there is neither an error nor a gloss", () => {
		const { container } = render(
			<Inspector
				result={selectResponse({ gloss: null, idle_text: "Pick a word" })}
				loading={false}
			/>,
		);

		expect(container.querySelector(".inspector-idle")).toHaveTextContent("Pick a word");
		expect(container.querySelector(".inspector-error")).not.toBeInTheDocument();
	});

	it("renders an error result with an alert, word link, and sentence link", () => {
		const { container } = render(
			<Inspector
				result={selectResponse({ gloss: null, error: "Could not look up this word." })}
				loading={false}
			/>,
		);

		expect(container.querySelector(".inspector-error")).toHaveAttribute("role", "alert");
		expect(screen.getByText("Could not look up this word.")).toBeInTheDocument();

		const wordLink = screen.getByRole("link", { name: "monde" });
		expect(wordLink).toHaveAttribute("href", "https://example.test/lookup/monde");
		expect(wordLink).toHaveAttribute("target", "_blank");
		expect(wordLink).toHaveAttribute("rel", "noopener noreferrer");

		const sentenceLink = screen.getByRole("link", { name: "Bonjour monde." });
		expect(sentenceLink).toHaveAttribute(
			"href",
			"https://example.test/lookup/Bonjour%20monde.",
		);
		expect(sentenceLink).toHaveAttribute("target", "_blank");
		expect(sentenceLink).toHaveAttribute("rel", "noopener noreferrer");
	});

	it("renders a gloss result with the word heading and details", () => {
		const { container } = render(<Inspector result={selectResponse()} loading={false} />);

		expect(screen.getByRole("heading", { name: "monde" })).toHaveAttribute("dir", "ltr");
		expect(container.querySelector(".inspector-translation")).toHaveTextContent("world");
		expect(container.querySelectorAll(".inspector-details dt")).toHaveLength(3);
		expect(
			Array.from(container.querySelectorAll(".inspector-details dd")).map(
				(item) => item.textContent,
			),
		).toEqual(["monde", "noun", "(no pronunciation)"]);
		expect(container.querySelector(".inspector-sentence")).toHaveTextContent(
			"Bonjour monde.",
		);
	});

	it("renders plain text when the lookup links are missing", () => {
		const { container } = render(
			<Inspector
				result={selectResponse({ lookup_link: null, sentence_lookup_link: null })}
				loading={false}
			/>,
		);

		expect(container.querySelectorAll("a")).toHaveLength(0);
		expect(screen.getByRole("heading", { name: "monde" })).toBeInTheDocument();
		expect(container.querySelector(".inspector-sentence")).toHaveTextContent(
			"Bonjour monde.",
		);
	});

	it("keeps the loading class and the previous content while a lookup is in flight", () => {
		const { container } = render(<Inspector result={selectResponse()} loading={true} />);

		expect(container.querySelector("#inspector")).toHaveClass("inspector", "loading");
		expect(screen.getByText("world")).toBeInTheDocument();
	});
});
