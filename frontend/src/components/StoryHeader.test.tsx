import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { readyState } from "../test/fixtures";
import StoryHeader, { formatStoryDate } from "./StoryHeader";

function renderHeader(overrides: Partial<Parameters<typeof StoryHeader>[0]> = {}) {
	const props = {
		targetLang: "fr",
		nativeLang: "en",
		stories: readyState.stories,
		selectedStoryId: 1 as number | null,
		buttonsDisabled: false,
		onNewStory: vi.fn(),
		onUploadStory: vi.fn(),
		onSelectStory: vi.fn(),
		onRemoveStory: vi.fn(),
		...overrides,
	};
	return { ...render(<StoryHeader {...props} />), props };
}

describe("StoryHeader", () => {
	afterEach(() => {
		cleanup();
		vi.restoreAllMocks();
	});

	it("formats story dates with a fixed locale and time zone", () => {
		expect(formatStoryDate("2026-12-13T00:00:00")).toBe("Dec 13, 2026, 12:00 AM");
		expect(formatStoryDate("2026-12-14T09:30:00Z")).toBe("Dec 14, 2026, 9:30 AM");
	});

	it("renders the tagline and languages from props without a picker when there are no stories", () => {
		const { container } = renderHeader({ stories: [] });

		expect(container.querySelector(".tagline")).toHaveTextContent(
			"Read a story in your target language, one word at a time.",
		);
		expect(container.querySelector(".languages")).toHaveTextContent("fr ⇒ en");
		expect(container.querySelector("#story-picker")).not.toBeInTheDocument();
		expect(screen.queryByRole("button", { name: "Remove" })).not.toBeInTheDocument();
	});

	it("disables the story action buttons when buttonsDisabled is set", () => {
		renderHeader({ buttonsDisabled: true });

		expect(screen.getByRole("button", { name: "New story" })).toBeDisabled();
		expect(screen.getByRole("button", { name: "Upload story" })).toBeDisabled();
	});

	it("calls onNewStory with the typed topic and clears the input", () => {
		const { container, props } = renderHeader();
		const topicInput = container.querySelector("#story-topic") as HTMLInputElement;
		expect(topicInput).toHaveAttribute("placeholder", "Describe a topic…");

		fireEvent.change(topicInput, { target: { value: "space opera" } });
		fireEvent.submit(container.querySelector(".new-story-form") as Element);

		expect(props.onNewStory).toHaveBeenCalledWith("space opera");
		expect(topicInput).toHaveValue("");
	});

	it("calls onUploadStory with the chosen file and clears the file input", () => {
		const { container, props } = renderHeader();
		const fileInput = container.querySelector("#story-file") as HTMLInputElement;
		expect(fileInput).toHaveAttribute("accept", ".txt,text/plain");
		const file = new File(["Bonjour monde."], "story.txt", { type: "text/plain" });

		fireEvent.change(fileInput, { target: { files: [file] } });
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);

		expect(props.onUploadStory).toHaveBeenCalledWith(file);
		expect(fileInput.value).toBe("");
	});

	it("formats the picker options, shows the placeholder, and reports the chosen story", () => {
		const { props } = renderHeader({ selectedStoryId: null });
		const select = screen.getByLabelText("Saved stories");

		expect(select).toHaveClass("story-select");
		expect(select).toHaveValue("");
		const placeholder = screen.getByRole("option", { name: "Select a story…" });
		expect(placeholder).toBeDisabled();
		expect((placeholder as HTMLOptionElement).selected).toBe(true);
		expect(
			screen.getByRole("option", { name: "Test story · Dec 13, 2026, 12:00 AM" }),
		).toBeInTheDocument();
		expect(
			screen.getByRole("option", { name: "Second story · Dec 14, 2026, 9:30 AM" }),
		).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Remove" })).toBeDisabled();

		fireEvent.change(select, { target: { value: "2" } });

		expect(props.onSelectStory).toHaveBeenCalledWith(2);
	});

	it("asks for confirmation before removing the selected story", () => {
		const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(false);
		const { props } = renderHeader();
		const removeButton = screen.getByRole("button", { name: "Remove" });
		expect(removeButton).not.toBeDisabled();

		fireEvent.click(removeButton);
		expect(confirmSpy).toHaveBeenCalledWith("Remove this story?");
		expect(props.onRemoveStory).not.toHaveBeenCalled();

		confirmSpy.mockReturnValue(true);
		fireEvent.click(removeButton);
		expect(props.onRemoveStory).toHaveBeenCalledWith(1);
	});
});
