import type { SelectResponse, StoryStateResponse, TranslationCheckResponse } from "../api";

export const readyState: StoryStateResponse = {
	state: "ready",
	direction: "ltr",
	target_lang: "fr",
	native_lang: "en",
	selected_story_id: 1,
	stories: [
		{ id: 1, title: "Test story", created_at: "2026-12-13T00:00:00" },
		{ id: 2, title: "Second story", created_at: "2026-12-14T09:30:00" },
	],
	story: {
		id: 1,
		title: "Test story",
		target_lang: "fr",
		native_lang: "en",
		sentences: [
			{ index: 0, text: "Bonjour monde.", tokens: ["Bonjour", "monde", "."] },
			{ index: 1, text: "Au revoir.", tokens: ["Au", "revoir", "."] },
		],
	},
	upload_error: null,
};

export const secondState: StoryStateResponse = {
	...readyState,
	selected_story_id: 2,
	story: {
		id: 2,
		title: "Second story",
		target_lang: "fr",
		native_lang: "en",
		sentences: [{ index: 0, text: "Salut monde.", tokens: ["Salut", "monde", "."] }],
	},
};

export const generatingState: StoryStateResponse = {
	...readyState,
	state: "generating",
	selected_story_id: null,
	stories: [],
	story: null,
};

export const idleState: StoryStateResponse = {
	...readyState,
	state: "idle",
	selected_story_id: null,
	stories: [],
	story: null,
};

export const errorState: StoryStateResponse = {
	...readyState,
	state: "error",
	selected_story_id: null,
	stories: [],
	story: null,
};

export interface FetchResponse {
	ok: boolean;
	status: number;
	json: () => Promise<unknown>;
}

export interface Deferred<T> {
	promise: Promise<T>;
	resolve: (value: T) => void;
}

export function deferred<T>(): Deferred<T> {
	let resolve!: (value: T) => void;
	const promise = new Promise<T>((resolvePromise) => {
		resolve = resolvePromise;
	});
	return { promise, resolve };
}

export function okResponse(payload: unknown): FetchResponse {
	return { ok: true, status: 200, json: async () => payload };
}

export function selectResponse(overrides: Partial<SelectResponse> = {}): SelectResponse {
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

export const feedbackResponse: TranslationCheckResponse = {
	feedback: { verdict: "Good translation.", corrections: [] },
	error: null,
};

export const correctionResponse: TranslationCheckResponse = {
	feedback: {
		verdict: "Close, but fix two things.",
		corrections: [
			{
				original: "J'ai allé",
				corrected: "Je suis allé",
				explanation: "Use être with aller in the passé composé.",
			},
			{
				original: "les maison",
				corrected: "les maisons",
				explanation: "The noun takes a plural s after les.",
			},
		],
	},
	error: null,
};
