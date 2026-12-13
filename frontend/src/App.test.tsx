import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import type { StoryStateResponse } from "./api";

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
		sentences: [{ index: 0, text: "Bonjour.", tokens: ["Bonjour", "."] }],
	},
	upload_error: null,
};

describe("App", () => {
	afterEach(() => {
		cleanup();
		vi.unstubAllGlobals();
	});

	it("renders the heading and the fetched ready state", async () => {
		const fetchMock = vi.fn().mockResolvedValue({
			ok: true,
			json: async () => readyState,
		});
		vi.stubGlobal("fetch", fetchMock);

		render(<App />);

		expect(await screen.findByRole("heading", { name: "Tutor" })).toBeInTheDocument();
		expect(await screen.findByText("ready")).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/story");
	});
});
