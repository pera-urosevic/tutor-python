import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { SelectResponse, StoryStateResponse } from "../api";
import StoryBody from "./StoryBody";

const readyState: StoryStateResponse = {
	state: "ready",
	direction: "ltr",
	target_lang: "fr",
	native_lang: "en",
	selected_story_id: 1,
	stories: [{ id: 1, title: "Test story", created_at: "2026-12-13T00:00:00" }],
	story: {
		id: 1,
		title: "Test story",
		target_lang: "fr",
		native_lang: "en",
		sentences: [{ index: 0, text: "Bonjour monde.", tokens: ["Bonjour", "monde", "."] }],
	},
	upload_error: null,
};

function storyState(overrides: Partial<StoryStateResponse> = {}): StoryStateResponse {
	return { ...readyState, ...overrides };
}

function gloss(overrides: Partial<SelectResponse> = {}): SelectResponse {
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
		lookup_link: null,
		sentence_lookup_link: null,
		direction: "ltr",
		audio_url: null,
		...overrides,
	};
}

function renderStoryBody(
	overrides: Partial<StoryStateResponse> = {},
	props: Partial<Parameters<typeof StoryBody>[0]> = {},
) {
	const onRetry = vi.fn();
	const onSelect = vi.fn();
	const result = render(
		<StoryBody
			storyState={storyState(overrides)}
			buttonsDisabled={false}
			onRetry={onRetry}
			selected={null}
			onSelect={onSelect}
			inspectorResult={null}
			isLookingUp={false}
			{...props}
		/>,
	);
	return { ...result, onRetry, onSelect };
}

describe("StoryBody", () => {
	afterEach(() => {
		cleanup();
	});

	it("renders the upload error when there is no story", () => {
		const { container } = renderStoryBody({
			story: null,
			upload_error: "Unsupported file.",
		});

		const alert = container.querySelector(".story-upload-error");
		expect(alert).toHaveAttribute("role", "alert");
		expect(container.querySelector(".upload-error-text")).toHaveTextContent("Unsupported file.");
		expect(container.querySelector(".generating")).not.toBeInTheDocument();
	});

	it("renders the generating branch", () => {
		const { container } = renderStoryBody({ state: "generating", story: null });

		expect(container.querySelector(".generating-text")).toHaveTextContent("Generating story...");
		expect(container.querySelector(".reader")).not.toBeInTheDocument();
		expect(container.querySelector("#inspector")).not.toBeInTheDocument();
	});

	it("renders the error branch and calls onRetry", () => {
		const { container, onRetry } = renderStoryBody({ state: "error", story: null });

		expect(container.querySelector(".story-error")).toHaveAttribute("role", "alert");
		expect(container.querySelector(".story-error-text")).toHaveTextContent(
			"Could not generate a story.",
		);

		const button = screen.getByRole("button", { name: "Try again" });
		expect(button).not.toBeDisabled();
		fireEvent.click(button);
		expect(onRetry).toHaveBeenCalledTimes(1);
	});

	it("disables the retry button while buttons are disabled", () => {
		renderStoryBody({ state: "error", story: null }, { buttonsDisabled: true });

		expect(screen.getByRole("button", { name: "Try again" })).toBeDisabled();
	});

	it("renders the story branch with the reader, inspector, and translation practice", () => {
		const { container, onSelect } = renderStoryBody({}, { inspectorResult: gloss() });

		expect(screen.getByRole("heading", { name: "Test story" })).toHaveAttribute("dir", "ltr");
		expect(container.querySelector(".reader")).toHaveAttribute("dir", "ltr");
		expect(container.querySelectorAll(".reader .sentence")).toHaveLength(1);
		expect(screen.getByText("world")).toBeInTheDocument();
		expect(container.querySelector(".translation-practice")).toBeInTheDocument();
		expect(container.querySelector(".upload-error")).not.toBeInTheDocument();

		fireEvent.click(screen.getByRole("button", { name: "monde" }));
		expect(onSelect).toHaveBeenCalledWith(0, 1);
	});

	it("shows the upload error inside the story branch when a story is present", () => {
		const { container } = renderStoryBody({ upload_error: "Could not upload." });

		expect(container.querySelector(".upload-error")).toHaveTextContent("Could not upload.");
		expect(container.querySelector(".story-upload-error")).not.toBeInTheDocument();
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
	});

	it("renders a friendly empty state instead of the raw machine state", () => {
		const { container } = renderStoryBody({ state: "ready", story: null });

		expect(
			screen.getByText("No story to show yet. Upload a story or create a new one."),
		).toBeInTheDocument();
		expect(container).not.toHaveTextContent("ready");
	});

	it("renders the same empty state for an idle generator", () => {
		const { container } = renderStoryBody({ state: "idle", story: null });

		expect(
			screen.getByText("No story to show yet. Upload a story or create a new one."),
		).toBeInTheDocument();
		expect(container.querySelector(".generating")).not.toBeInTheDocument();
		expect(container).not.toHaveTextContent("idle");
	});
});
