import { afterEach, describe, expect, it, vi } from "vitest";
import {
	checkTranslation,
	fetchStory,
	fetchWordsRound,
	selectWord,
	type StoryStateResponse,
} from "./api";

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

interface FetchResponse {
	ok: boolean;
	status: number;
	json: () => Promise<unknown>;
}

const wordsRound = {
	story_id: 1,
	story_title: "Test story",
	direction: "ltr",
	sentence_tokens: ["Bonjour", "monde", "."],
	goal_index: 1,
	options: ["monde", "chat", "chien", "maison", "table", "chaise"],
	answer: "monde",
};

function okResponse(payload: unknown): FetchResponse {
	return { ok: true, status: 200, json: async () => payload };
}

function stubFetch(response: FetchResponse) {
	const fetchMock = vi.fn(async () => response);
	vi.stubGlobal("fetch", fetchMock);
	return fetchMock;
}

describe("api", () => {
	afterEach(() => {
		vi.unstubAllGlobals();
	});

	it("resolves a valid story state", async () => {
		stubFetch(okResponse(readyState));

		await expect(fetchStory()).resolves.toEqual(readyState);
	});

	it("rejects with the story endpoint message on a non-OK response", async () => {
		stubFetch({ ok: false, status: 500, json: async () => ({}) });

		await expect(fetchStory()).rejects.toThrow("Failed to load story: 500");
	});

	it("rejects with the select endpoint message on a non-OK response", async () => {
		stubFetch({ ok: false, status: 503, json: async () => ({}) });

		await expect(selectWord({ sentence: 0, token: 1 })).rejects.toThrow(
			"Failed to select word: 503",
		);
	});

	it("rejects a malformed story payload", async () => {
		stubFetch(okResponse({}));

		await expect(fetchStory()).rejects.toThrow("Malformed StoryStateResponse payload");
	});

	it("rejects a story payload with a wrong-typed top-level field", async () => {
		stubFetch(okResponse({ ...readyState, stories: "not an array" }));

		await expect(fetchStory()).rejects.toThrow("Malformed StoryStateResponse payload");
	});

	it("rejects a malformed select payload", async () => {
		stubFetch(okResponse({}));

		await expect(selectWord({ sentence: 0, token: 1 })).rejects.toThrow(
			"Malformed SelectResponse payload",
		);
	});

	it("rejects a malformed translation payload", async () => {
		stubFetch(okResponse({}));

		await expect(checkTranslation({ translation: "Bonjour." })).rejects.toThrow(
			"Malformed TranslationCheckResponse payload",
		);
	});

	it("resolves a valid Words round", async () => {
		stubFetch(okResponse(wordsRound));

		await expect(fetchWordsRound()).resolves.toEqual(wordsRound);
	});

	it("rejects a malformed Words round payload", async () => {
		stubFetch(okResponse({ ...wordsRound, options: ["monde"] }));

		await expect(fetchWordsRound()).rejects.toThrow("Malformed WordsRoundResponse payload");
	});

	it("rejects with the Words endpoint message on a non-OK response", async () => {
		stubFetch({ ok: false, status: 409, json: async () => ({}) });

		await expect(fetchWordsRound()).rejects.toThrow("Failed to load Words round: 409");
	});
});
