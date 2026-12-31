import { afterEach, describe, expect, it, vi } from "vitest";
import {
	activateProfile,
	ApiError,
	checkTranslation,
	createProfile,
	deleteProfile,
	errorMessage,
	fetchProfiles,
	fetchStory,
	fetchWordsRound,
	selectWord,
	type ProfileRequest,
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
	gloss: {
		surface: "monde",
		lemma: "monde",
		translation: "world",
		pos: "NOUN",
		pronunciation: null,
	},
	word_text: "monde",
	sentence_text: "Bonjour monde.",
	lookup_link: "https://translate.google.com/?text=monde",
	sentence_lookup_link: "https://translate.google.com/?text=Bonjour%20monde.",
	direction: "ltr",
	audio_url: "/api/audio/1",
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

const profileRequest: ProfileRequest = {
	name: "Default",
	target_lang: "fr",
	native_lang: "en",
	direction: "ltr",
	level: "intermediate",
	lookup_url: "https://translate.google.com/?text={word}",
	chat_model: "gemma4",
	voice: "default",
	ai_url: "https://ai.example.test",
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

	it("rejects with the story endpoint detail on a non-OK response", async () => {
		stubFetch({ ok: false, status: 404, json: async () => ({ detail: "Story not found" }) });

		await expect(fetchStory()).rejects.toMatchObject({
			status: 404,
			detail: "Story not found",
			message: "Story not found",
		});
	});

	it("rejects with the select endpoint detail on a non-OK response", async () => {
		stubFetch({ ok: false, status: 404, json: async () => ({ detail: "Word not found" }) });

		await expect(selectWord({ sentence: 0, token: 1 })).rejects.toThrow("Word not found");
	});

	it("uses the status fallback message when the error body has no detail", async () => {
		stubFetch({ ok: false, status: 500, json: async () => ({}) });

		await expect(fetchStory()).rejects.toThrow("Request failed with status 500");
	});

	it("uses the status fallback message when the error body is not JSON", async () => {
		stubFetch({
			ok: false,
			status: 502,
			json: async () => {
				throw new Error("not json");
			},
		});

		await expect(fetchStory()).rejects.toThrow("Request failed with status 502");
	});

	it("serializes non-string details and only uses non-empty details in errorMessage", async () => {
		stubFetch({
			ok: false,
			status: 422,
			json: async () => ({ detail: [{ msg: "name must not be blank" }] }),
		});

		await expect(fetchStory()).rejects.toThrow('[{"msg":"name must not be blank"}]');
		expect(errorMessage(new ApiError(500, ""), "Fallback")).toBe("Fallback");
		expect(errorMessage(new ApiError(404, "Missing"), "Fallback")).toBe("Missing");
		expect(errorMessage(new Error("network"), "Fallback")).toBe("Fallback");
	});

	it("rejects a malformed story payload", async () => {
		stubFetch(okResponse({}));

		await expect(fetchStory()).rejects.toThrow("Malformed StoryStateResponse payload");
	});

	it("rejects a story payload with a wrong-typed top-level field", async () => {
		stubFetch(okResponse({ ...readyState, stories: "not an array" }));

		await expect(fetchStory()).rejects.toThrow("Malformed StoryStateResponse payload");
	});

	it("rejects a story payload with malformed nested stories or sentences", async () => {
		stubFetch(okResponse({ ...readyState, stories: [{ id: 1 }] }));
		await expect(fetchStory()).rejects.toThrow("Malformed StoryStateResponse payload");

		stubFetch(
			okResponse({
				...readyState,
				story: { ...readyState.story, sentences: [{ index: 0, text: "Bonjour." }] },
			}),
		);
		await expect(fetchStory()).rejects.toThrow("Malformed StoryStateResponse payload");
	});

	it("resolves a select payload with an audio URL", async () => {
		stubFetch(okResponse(selectPayload));

		await expect(selectWord({ sentence: 0, token: 1 })).resolves.toEqual(selectPayload);
	});

	it("resolves a select payload with a null audio URL and null gloss", async () => {
		const withoutAudio = { ...selectPayload, audio_url: null, gloss: null };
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

	it("rejects a select payload with a malformed gloss", async () => {
		stubFetch(okResponse({ ...selectPayload, gloss: { surface: "monde", lemma: "monde" } }));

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

	it("rejects a translation payload with malformed feedback", async () => {
		stubFetch(
			okResponse({
				feedback: { verdict: 42, corrections: [] },
			}),
		);

		await expect(checkTranslation({ translation: "Bonjour." })).rejects.toThrow(
			"Malformed TranslationCheckResponse payload",
		);

		stubFetch(
			okResponse({
				feedback: { verdict: "Good.", corrections: [{ original: "x" }] },
			}),
		);

		await expect(checkTranslation({ translation: "Bonjour." })).rejects.toThrow(
			"Malformed TranslationCheckResponse payload",
		);
	});

	it("resolves a translation response with corrections", async () => {
		const payload = {
			feedback: {
				verdict: "Close.",
				corrections: [
					{ original: "J'ai allé", corrected: "Je suis allé", explanation: "Use être." },
				],
			},
		};
		stubFetch(okResponse(payload));

		await expect(checkTranslation({ translation: "J'ai allé." })).resolves.toEqual(payload);
	});

	it("resolves a valid Words round", async () => {
		stubFetch(okResponse(wordsRound));

		await expect(fetchWordsRound()).resolves.toEqual(wordsRound);
	});

	it("resolves a Words round with a null lookup link", async () => {
		const withoutLink = { ...wordsRound, lookup_link: null };
		stubFetch(okResponse(withoutLink));

		await expect(fetchWordsRound()).resolves.toEqual(withoutLink);
	});

	it("rejects a Words round with a null gloss or malformed gloss", async () => {
		stubFetch(okResponse({ ...wordsRound, gloss: null }));

		await expect(fetchWordsRound()).rejects.toThrow("Malformed WordsRoundResponse payload");

		stubFetch(okResponse({ ...wordsRound, gloss: { ...wordsRound.gloss, translation: 42 } }));

		await expect(fetchWordsRound()).rejects.toThrow("Malformed WordsRoundResponse payload");
	});

	it("rejects a malformed Words round payload", async () => {
		stubFetch(okResponse({ ...wordsRound, options: ["monde"] }));

		await expect(fetchWordsRound()).rejects.toThrow("Malformed WordsRoundResponse payload");
	});

	it("rejects with the Words endpoint detail on a non-OK response", async () => {
		stubFetch({
			ok: false,
			status: 409,
			json: async () => ({ detail: "Not enough glossed words yet." }),
		});

		await expect(fetchWordsRound()).rejects.toThrow("Not enough glossed words yet.");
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

	it("rejects with the profiles endpoint detail on a non-OK response", async () => {
		stubFetch({
			ok: false,
			status: 500,
			json: async () => ({ detail: "Could not load profiles" }),
		});

		await expect(fetchProfiles()).rejects.toThrow("Could not load profiles");
	});

	it("posts a full profile payload and resolves the created one", async () => {
		const fetchMock = stubFetch(okResponse(profile));

		await expect(createProfile(profileRequest)).resolves.toEqual(profile);
		expect(fetchMock).toHaveBeenCalledWith("/api/profiles", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(profileRequest),
		});
	});

	it("updates a profile by id with a full payload and resolves the updated one", async () => {
		const renamed = { ...profile, name: "Renamed" };
		const fetchMock = stubFetch(okResponse(renamed));
		const update = { ...profileRequest, name: "Renamed", ai_key: "new-key" };

		await expect(updateProfile(1, update)).resolves.toEqual(renamed);
		expect(fetchMock).toHaveBeenCalledWith("/api/profiles/1", {
			method: "PUT",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(update),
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

	it("rejects with the save endpoint detail on a non-OK response", async () => {
		stubFetch({
			ok: false,
			status: 409,
			json: async () => ({ detail: "A profile named Default already exists." }),
		});

		await expect(createProfile(profileRequest)).rejects.toThrow(
			"A profile named Default already exists.",
		);
	});
});
