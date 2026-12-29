import { afterEach, describe, expect, it, vi } from "vitest";
import {
	activateProfile,
	checkTranslation,
	createProfile,
	deleteProfile,
	fetchProfiles,
	fetchStory,
	fetchWordsRound,
	selectWord,
	type StoryStateResponse,
	updateProfile,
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
	gloss: {
		surface: "monde",
		lemma: "monde",
		translation: "world",
		pos: "NOUN",
		pronunciation: null,
	},
	lookup_link: "https://translate.google.com/?text=monde",
};

const selectPayload = {
	idle_text: "Select a word",
	gloss: {
		surface: "monde",
		lemma: "monde",
		translation: "world",
		pos: "NOUN",
		pronunciation: null,
	},
	error: null,
	word_text: "monde",
	sentence_text: "Bonjour monde.",
	lookup_link: "https://translate.google.com/?text=monde",
	sentence_lookup_link: "https://translate.google.com/?text=Bonjour%20monde.",
	direction: "ltr",
	audio_url: "/api/audio?story_id=1&sentence=0",
};

const profile = {
	id: 1,
	name: "Default",
	is_active: true,
	target_lang: "fr",
	native_lang: "en",
	direction: "ltr",
	level: "intermediate",
	lookup_url: "https://translate.google.com/?text={word}",
	chat_model: "gemma4",
	voice: "default",
	ai_url: "https://ai.example.test",
	has_key: true,
	llm_timeout: 300,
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

	it("resolves a select payload with an audio URL", async () => {
		stubFetch(okResponse(selectPayload));

		await expect(selectWord({ sentence: 0, token: 1 })).resolves.toEqual(selectPayload);
	});

	it("resolves a select payload with a null audio URL", async () => {
		const withoutAudio = { ...selectPayload, audio_url: null };
		stubFetch(okResponse(withoutAudio));

		await expect(selectWord({ sentence: 0, token: 1 })).resolves.toEqual(withoutAudio);
	});

	it("rejects a select payload without an audio URL", async () => {
		const missingAudio: Record<string, unknown> = { ...selectPayload };
		delete missingAudio.audio_url;
		stubFetch(okResponse(missingAudio));

		await expect(selectWord({ sentence: 0, token: 1 })).rejects.toThrow(
			"Malformed SelectResponse payload",
		);
	});

	it("rejects a select payload with a non-string audio URL", async () => {
		stubFetch(okResponse({ ...selectPayload, audio_url: 42 }));

		await expect(selectWord({ sentence: 0, token: 1 })).rejects.toThrow(
			"Malformed SelectResponse payload",
		);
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

	it("resolves a Words round with a null gloss and lookup link", async () => {
		const withoutGloss = { ...wordsRound, gloss: null, lookup_link: null };
		stubFetch(okResponse(withoutGloss));

		await expect(fetchWordsRound()).resolves.toEqual(withoutGloss);
	});

	it("rejects a malformed Words round payload", async () => {
		stubFetch(okResponse({ ...wordsRound, options: ["monde"] }));

		await expect(fetchWordsRound()).rejects.toThrow("Malformed WordsRoundResponse payload");
	});

	it("rejects with the Words endpoint message on a non-OK response", async () => {
		stubFetch({ ok: false, status: 409, json: async () => ({}) });

		await expect(fetchWordsRound()).rejects.toThrow("Failed to load Words round: 409");
	});

	it("resolves profiles that report the key as has_key only", async () => {
		stubFetch(okResponse([profile]));

		const [loaded] = await fetchProfiles();

		expect(loaded).toEqual(profile);
		expect(loaded.has_key).toBe(true);
		expect(loaded).not.toHaveProperty("ai_key");
	});

	it("rejects a malformed profile payload", async () => {
		stubFetch(okResponse([{ ...profile, has_key: "yes" }]));

		await expect(fetchProfiles()).rejects.toThrow("Malformed ProfileResponse payload");
	});

	it("rejects a profile payload without a string voice", async () => {
		stubFetch(okResponse([{ ...profile, voice: 42 }]));

		await expect(fetchProfiles()).rejects.toThrow("Malformed ProfileResponse payload");
	});

	it("rejects with the profiles endpoint message on a non-OK response", async () => {
		stubFetch({ ok: false, status: 500, json: async () => ({}) });

		await expect(fetchProfiles()).rejects.toThrow("Failed to load profiles: 500");
	});

	it("posts a profile and resolves the created one", async () => {
		const fetchMock = stubFetch(okResponse(profile));

		await expect(createProfile({ name: "Default" })).resolves.toEqual(profile);
		expect(fetchMock).toHaveBeenCalledWith("/api/profiles", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ name: "Default" }),
		});
	});

	it("updates a profile by id and resolves the updated one", async () => {
		const renamed = { ...profile, name: "Renamed" };
		const fetchMock = stubFetch(okResponse(renamed));

		await expect(updateProfile(1, { name: "Renamed" })).resolves.toEqual(renamed);
		expect(fetchMock).toHaveBeenCalledWith("/api/profiles/1", {
			method: "PUT",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ name: "Renamed" }),
		});
	});

	it("deletes a profile and resolves the remaining list", async () => {
		const fetchMock = stubFetch(okResponse([]));

		await expect(deleteProfile(1)).resolves.toEqual([]);
		expect(fetchMock).toHaveBeenCalledWith("/api/profiles/1", { method: "DELETE" });
	});

	it("activates a profile and resolves it", async () => {
		const fetchMock = stubFetch(okResponse(profile));

		await expect(activateProfile(1)).resolves.toEqual(profile);
		expect(fetchMock).toHaveBeenCalledWith("/api/profiles/1/activate", { method: "POST" });
	});

	it("rejects with the save endpoint message on a non-OK response", async () => {
		stubFetch({ ok: false, status: 409, json: async () => ({}) });

		await expect(createProfile({ name: "Default" })).rejects.toThrow(
			"Failed to save profile: 409",
		);
	});
});
