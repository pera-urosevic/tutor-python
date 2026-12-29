import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { SelectResponse } from "../api";
import Inspector from "./Inspector";

const AUDIO_URL = "/api/audio?story_id=1&sentence=0";
const NEXT_AUDIO_URL = "/api/audio?story_id=1&sentence=1";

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
		audio_url: null,
		...overrides,
	};
}

function mockMedia() {
	const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue();
	const pause = vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
	return { play, pause };
}

describe("Inspector", () => {
	afterEach(() => {
		cleanup();
		vi.restoreAllMocks();
	});

	it("renders the idle prompt when there is no result", () => {
		const { container } = render(<Inspector result={null} loading={false} />);

		expect(container.querySelector("#inspector")).toHaveClass("inspector");
		expect(container.querySelector(".inspector-idle")).toHaveTextContent("Select a word");
	});

	it("renders the idle text when there is neither an error nor a gloss", () => {
		const { container } = render(<Inspector result={selectResponse({ gloss: null, idle_text: "Pick a word" })} loading={false} />);

		expect(container.querySelector(".inspector-idle")).toHaveTextContent("Pick a word");
		expect(container.querySelector(".inspector-error")).not.toBeInTheDocument();
	});

	it("renders an error result with an alert, word link, and sentence link", () => {
		const { container } = render(<Inspector result={selectResponse({ gloss: null, error: "Could not look up this word." })} loading={false} />);

		expect(container.querySelector(".inspector-error")).toHaveAttribute("role", "alert");
		expect(screen.getByText("Could not look up this word.")).toBeInTheDocument();

		const wordLink = screen.getByRole("link", { name: "monde" });
		expect(wordLink).toHaveAttribute("href", "https://example.test/lookup/monde");
		expect(wordLink).toHaveAttribute("target", "_blank");
		expect(wordLink).toHaveAttribute("rel", "noopener noreferrer");

		const sentenceLink = screen.getByRole("link", { name: "Bonjour monde." });
		expect(sentenceLink).toHaveAttribute("href", "https://example.test/lookup/Bonjour%20monde.");
		expect(sentenceLink).toHaveAttribute("target", "_blank");
		expect(sentenceLink).toHaveAttribute("rel", "noopener noreferrer");
	});

	it("renders a gloss result with the word heading and details", () => {
		const { container } = render(<Inspector result={selectResponse()} loading={false} />);

		expect(screen.getByRole("heading", { name: "monde" })).toHaveAttribute("dir", "ltr");
		expect(container.querySelector(".inspector-translation")).toHaveTextContent("world");
		expect(container.querySelectorAll(".inspector-details dt")).toHaveLength(3);
		expect(Array.from(container.querySelectorAll(".inspector-details dd")).map((item) => item.textContent)).toEqual(["monde", "noun", "(no pronunciation)"]);
		expect(container.querySelector(".inspector-sentence")).toHaveTextContent("Bonjour monde.");
	});

	it("renders plain text when the lookup links are missing", () => {
		const { container } = render(<Inspector result={selectResponse({ lookup_link: null, sentence_lookup_link: null })} loading={false} />);

		expect(container.querySelectorAll("a")).toHaveLength(0);
		expect(screen.getByRole("heading", { name: "monde" })).toBeInTheDocument();
		expect(container.querySelector(".inspector-sentence")).toHaveTextContent("Bonjour monde.");
	});

	it("keeps the loading class and the previous content while a lookup is in flight", () => {
		const { container } = render(<Inspector result={selectResponse()} loading={true} />);

		expect(container.querySelector("#inspector")).toHaveClass("inspector", "loading");
		expect(screen.getByText("world")).toBeInTheDocument();
	});

	it("shows the play button only for a gloss with an audio URL", () => {
		const { container, rerender } = render(<Inspector result={selectResponse({ audio_url: AUDIO_URL })} loading={false} />);
		const audio = container.querySelector("audio");

		expect(screen.getByRole("button", { name: "Listen sentence" })).toBeInTheDocument();
		expect(audio).toHaveAttribute("src", AUDIO_URL);
		expect(audio).toHaveAttribute("hidden");

		rerender(<Inspector result={selectResponse({ audio_url: null })} loading={false} />);

		expect(screen.queryByRole("button", { name: "Listen sentence" })).not.toBeInTheDocument();
		expect(audio).not.toHaveAttribute("src");

		rerender(<Inspector result={selectResponse({ gloss: null, error: "Could not look up this word.", audio_url: AUDIO_URL })} loading={false} />);

		expect(screen.queryByRole("button", { name: "Listen sentence" })).not.toBeInTheDocument();
		expect(audio).not.toHaveAttribute("src");

		rerender(<Inspector result={selectResponse({ gloss: null, error: null, audio_url: AUDIO_URL })} loading={false} />);

		expect(screen.queryByRole("button", { name: "Listen sentence" })).not.toBeInTheDocument();
		expect(audio).not.toHaveAttribute("src");

		rerender(<Inspector result={null} loading={false} />);

		expect(screen.queryByRole("button", { name: "Listen sentence" })).not.toBeInTheDocument();
		expect(audio).not.toHaveAttribute("src");
	});

	it("toggles playback and shows the starting state until play resolves", async () => {
		let resolvePlay!: () => void;
		const playPromise = new Promise<void>((resolve) => {
			resolvePlay = resolve;
		});
		const play = vi.spyOn(HTMLMediaElement.prototype, "play").mockReturnValue(playPromise);
		const pause = vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
		render(<Inspector result={selectResponse({ audio_url: AUDIO_URL })} loading={false} />);

		fireEvent.click(screen.getByRole("button", { name: "Listen sentence" }));

		expect(play).toHaveBeenCalledTimes(1);
		const startingButton = screen.getByRole("button", { name: "Listen sentence" });
		expect(startingButton).toBeDisabled();
		expect(startingButton).toHaveAttribute("aria-busy", "true");

		resolvePlay();
		await waitFor(() => {
			expect(screen.getByRole("button", { name: "Pause sentence" })).toBeEnabled();
		});

		fireEvent.click(screen.getByRole("button", { name: "Pause sentence" }));

		expect(pause).toHaveBeenCalledTimes(1);
		expect(screen.getByRole("button", { name: "Listen sentence" })).toBeEnabled();
	});

	it("pauses and resets playback when the audio URL changes", async () => {
		const { play, pause } = mockMedia();
		const { container, rerender } = render(<Inspector result={selectResponse({ audio_url: AUDIO_URL })} loading={false} />);
		fireEvent.click(screen.getByRole("button", { name: "Listen sentence" }));
		await waitFor(() => {
			expect(screen.getByRole("button", { name: "Pause sentence" })).toBeInTheDocument();
		});

		rerender(<Inspector result={selectResponse({ audio_url: NEXT_AUDIO_URL })} loading={false} />);

		expect(pause).toHaveBeenCalledTimes(1);
		expect(screen.getByRole("button", { name: "Listen sentence" })).toBeInTheDocument();
		expect(container.querySelector("audio")).toHaveAttribute("src", NEXT_AUDIO_URL);

		fireEvent.click(screen.getByRole("button", { name: "Listen sentence" }));
		await waitFor(() => {
			expect(screen.getByRole("button", { name: "Pause sentence" })).toBeInTheDocument();
		});
		expect(play).toHaveBeenCalledTimes(2);

		rerender(<Inspector result={selectResponse({ audio_url: null })} loading={false} />);

		expect(pause).toHaveBeenCalledTimes(2);
		expect(screen.queryByRole("button", { name: "Listen sentence" })).not.toBeInTheDocument();
		expect(container.querySelector("audio")).not.toHaveAttribute("src");
	});

	it("pauses playback when the Inspector unmounts", async () => {
		const { pause } = mockMedia();
		const { unmount } = render(<Inspector result={selectResponse({ audio_url: AUDIO_URL })} loading={false} />);
		fireEvent.click(screen.getByRole("button", { name: "Listen sentence" }));
		await waitFor(() => {
			expect(screen.getByRole("button", { name: "Pause sentence" })).toBeInTheDocument();
		});

		unmount();

		expect(pause).toHaveBeenCalledTimes(1);
	});

	it("shows a playback error until the next play attempt", () => {
		const { play } = mockMedia();
		const { container } = render(<Inspector result={selectResponse({ audio_url: AUDIO_URL })} loading={false} />);
		const audio = container.querySelector("audio");
		expect(audio).not.toBeNull();

		fireEvent.error(audio as HTMLAudioElement);

		const alert = screen.getByRole("alert");
		expect(alert).toHaveTextContent("Could not play audio.");

		fireEvent.click(screen.getByRole("button", { name: "Listen sentence" }));

		expect(screen.queryByRole("alert")).not.toBeInTheDocument();
		expect(play).toHaveBeenCalledTimes(1);
	});
});
