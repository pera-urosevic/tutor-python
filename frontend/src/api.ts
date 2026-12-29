export type StoryState = "idle" | "ready" | "generating" | "error";

export interface StorySummaryResponse {
	id: number;
	title: string;
	created_at: string;
}

export interface SentenceResponse {
	index: number;
	text: string;
	tokens: string[];
}

export interface StoryResponse {
	id: number;
	title: string;
	target_lang: string;
	native_lang: string;
	sentences: SentenceResponse[];
}

export interface StoryStateResponse {
	state: StoryState;
	direction: string;
	target_lang: string;
	native_lang: string;
	selected_story_id: number | null;
	stories: StorySummaryResponse[];
	story: StoryResponse | null;
	upload_error: string | null;
}

export interface WordsRoundResponse {
	story_id: number;
	story_title: string;
	direction: string;
	sentence_tokens: string[];
	goal_index: number;
	options: string[];
	answer: string;
	gloss: WordGlossResponse | null;
	lookup_link: string | null;
}

export interface WordGlossResponse {
	surface: string;
	lemma: string;
	translation: string;
	pos: string;
	pronunciation: string | null;
}

export interface SelectRequest {
	sentence: number;
	token: number;
	story_id?: number;
}

export interface SelectResponse {
	idle_text: string;
	gloss: WordGlossResponse | null;
	error: string | null;
	word_text: string;
	sentence_text: string;
	lookup_link: string | null;
	sentence_lookup_link: string | null;
	direction: string;
	audio_url: string | null;
}

export interface TranslationCorrectionResponse {
	original: string;
	corrected: string;
	explanation: string;
}

export interface TranslationFeedbackResponse {
	verdict: string;
	corrections: TranslationCorrectionResponse[];
}

export interface TranslationCheckRequest {
	translation: string;
	story_id?: number;
}

export interface TranslationCheckResponse {
	feedback: TranslationFeedbackResponse | null;
	error: string | null;
}

export interface ProfileResponse {
	id: number;
	name: string;
	is_active: boolean;
	target_lang: string;
	native_lang: string;
	direction: string;
	level: string;
	lookup_url: string;
	chat_model: string;
	voice: string;
	ai_url: string;
	has_key: boolean;
	llm_timeout: number;
}

export interface ProfileRequest {
	name: string;
	target_lang?: string;
	native_lang?: string;
	direction?: string;
	level?: string;
	lookup_url?: string;
	chat_model?: string;
	voice?: string;
	ai_url?: string;
	ai_key?: string;
	llm_timeout?: number;
}

class HttpError extends Error {
	readonly status: number;

	constructor(status: number) {
		super(`Request failed with status ${status}`);
		this.name = "HttpError";
		this.status = status;
	}
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
	const response = init === undefined ? await fetch(url) : await fetch(url, init);
	if (!response.ok) {
		throw new HttpError(response.status);
	}
	return (await response.json()) as T;
}

function withEndpointMessage(message: string) {
	return (error: unknown): never => {
		if (error instanceof HttpError) {
			throw new Error(`${message}: ${error.status}`);
		}
		throw error;
	};
}

function isRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNullableString(value: unknown): value is string | null {
	return value === null || typeof value === "string";
}

function isNullableRecord(value: unknown): value is Record<string, unknown> | null {
	return value === null || isRecord(value);
}

function isStringArray(value: unknown): value is string[] {
	return Array.isArray(value) && value.every((item) => typeof item === "string");
}

function isStoryStateResponse(value: unknown): value is StoryStateResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		(value.state === "idle" ||
			value.state === "ready" ||
			value.state === "generating" ||
			value.state === "error") &&
		typeof value.direction === "string" &&
		typeof value.target_lang === "string" &&
		typeof value.native_lang === "string" &&
		(value.selected_story_id === null || typeof value.selected_story_id === "number") &&
		Array.isArray(value.stories) &&
		isNullableRecord(value.story) &&
		isNullableString(value.upload_error)
	);
}

function isSelectResponse(value: unknown): value is SelectResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		typeof value.idle_text === "string" &&
		isNullableRecord(value.gloss) &&
		isNullableString(value.error) &&
		typeof value.word_text === "string" &&
		typeof value.sentence_text === "string" &&
		isNullableString(value.lookup_link) &&
		isNullableString(value.sentence_lookup_link) &&
		typeof value.direction === "string" &&
		isNullableString(value.audio_url)
	);
}

function isTranslationCheckResponse(value: unknown): value is TranslationCheckResponse {
	if (!isRecord(value)) {
		return false;
	}
	return isNullableRecord(value.feedback) && isNullableString(value.error);
}

function isWordsRoundResponse(value: unknown): value is WordsRoundResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		typeof value.story_id === "number" &&
		typeof value.story_title === "string" &&
		typeof value.direction === "string" &&
		isStringArray(value.sentence_tokens) &&
		value.sentence_tokens.length > 0 &&
		typeof value.goal_index === "number" &&
		Number.isInteger(value.goal_index) &&
		value.goal_index >= 0 &&
		value.goal_index < value.sentence_tokens.length &&
		isStringArray(value.options) &&
		value.options.length === 6 &&
		typeof value.answer === "string" &&
		value.answer === value.sentence_tokens[value.goal_index] &&
		value.options.includes(value.answer) &&
		isNullableRecord(value.gloss) &&
		isNullableString(value.lookup_link)
	);
}

function isProfileResponse(value: unknown): value is ProfileResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		typeof value.id === "number" &&
		typeof value.name === "string" &&
		typeof value.is_active === "boolean" &&
		typeof value.target_lang === "string" &&
		typeof value.native_lang === "string" &&
		typeof value.direction === "string" &&
		typeof value.level === "string" &&
		typeof value.lookup_url === "string" &&
		typeof value.chat_model === "string" &&
		typeof value.voice === "string" &&
		typeof value.ai_url === "string" &&
		typeof value.has_key === "boolean" &&
		typeof value.llm_timeout === "number"
	);
}

function isProfileList(value: unknown): value is ProfileResponse[] {
	return Array.isArray(value) && value.every(isProfileResponse);
}

function parseStoryState(value: unknown): StoryStateResponse {
	if (!isStoryStateResponse(value)) {
		throw new Error("Malformed StoryStateResponse payload");
	}
	return value;
}

function parseSelectResponse(value: unknown): SelectResponse {
	if (!isSelectResponse(value)) {
		throw new Error("Malformed SelectResponse payload");
	}
	return value;
}

function parseTranslationCheckResponse(value: unknown): TranslationCheckResponse {
	if (!isTranslationCheckResponse(value)) {
		throw new Error("Malformed TranslationCheckResponse payload");
	}
	return value;
}

function parseWordsRoundResponse(value: unknown): WordsRoundResponse {
	if (!isWordsRoundResponse(value)) {
		throw new Error("Malformed WordsRoundResponse payload");
	}
	return value;
}

function parseProfile(value: unknown): ProfileResponse {
	if (!isProfileResponse(value)) {
		throw new Error("Malformed ProfileResponse payload");
	}
	return value;
}

function parseProfileList(value: unknown): ProfileResponse[] {
	if (!isProfileList(value)) {
		throw new Error("Malformed ProfileResponse payload");
	}
	return value;
}

export async function fetchStory(storyId?: number): Promise<StoryStateResponse> {
	const url = storyId === undefined ? "/api/story" : `/api/story?story_id=${storyId}`;
	return request<unknown>(url)
		.then(parseStoryState)
		.catch(withEndpointMessage("Failed to load story"));
}

export async function regenerateStory(topic?: string): Promise<StoryStateResponse> {
	return request<unknown>("/api/story/regenerate", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(topic === undefined ? {} : { topic }),
	})
		.then(parseStoryState)
		.catch(withEndpointMessage("Failed to regenerate story"));
}

export async function uploadStory(file: File): Promise<StoryStateResponse> {
	const formData = new FormData();
	formData.append("story_file", file);
	return request<unknown>("/api/story/upload", {
		method: "POST",
		body: formData,
	})
		.then(parseStoryState)
		.catch(withEndpointMessage("Failed to upload story"));
}

export async function deleteStory(storyId: number): Promise<StoryStateResponse> {
	return request<unknown>("/api/story/delete", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ story_id: storyId }),
	})
		.then(parseStoryState)
		.catch(withEndpointMessage("Failed to delete story"));
}

export async function selectWord(payload: SelectRequest): Promise<SelectResponse> {
	return request<unknown>("/api/select", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	})
		.then(parseSelectResponse)
		.catch(withEndpointMessage("Failed to select word"));
}

export async function checkTranslation(
	payload: TranslationCheckRequest,
): Promise<TranslationCheckResponse> {
	return request<unknown>("/api/translation/check", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	})
		.then(parseTranslationCheckResponse)
		.catch(withEndpointMessage("Failed to check translation"));
}

export async function fetchWordsRound(): Promise<WordsRoundResponse> {
	return request<unknown>("/api/words/round")
		.then(parseWordsRoundResponse)
		.catch(withEndpointMessage("Failed to load Words round"));
}

export async function fetchProfiles(): Promise<ProfileResponse[]> {
	return request<unknown>("/api/profiles")
		.then(parseProfileList)
		.catch(withEndpointMessage("Failed to load profiles"));
}

export async function createProfile(payload: ProfileRequest): Promise<ProfileResponse> {
	return request<unknown>("/api/profiles", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	})
		.then(parseProfile)
		.catch(withEndpointMessage("Failed to save profile"));
}

export async function updateProfile(
	profileId: number,
	payload: ProfileRequest,
): Promise<ProfileResponse> {
	return request<unknown>(`/api/profiles/${profileId}`, {
		method: "PUT",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	})
		.then(parseProfile)
		.catch(withEndpointMessage("Failed to save profile"));
}

export async function deleteProfile(profileId: number): Promise<ProfileResponse[]> {
	return request<unknown>(`/api/profiles/${profileId}`, { method: "DELETE" })
		.then(parseProfileList)
		.catch(withEndpointMessage("Failed to delete profile"));
}

export async function activateProfile(profileId: number): Promise<ProfileResponse> {
	return request<unknown>(`/api/profiles/${profileId}/activate`, { method: "POST" })
		.then(parseProfile)
		.catch(withEndpointMessage("Failed to activate profile"));
}
