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
}

export interface WordGlossResponse {
	surface: string;
	lemma: string;
	translation: string;
	pos: string;
	pronunciation: string | null;
}

export interface WordsRoundResponse {
	story_id: number;
	story_title: string;
	direction: string;
	sentence_tokens: string[];
	goal_index: number;
	options: string[];
	answer: string;
	gloss: WordGlossResponse;
	lookup_link: string | null;
}

export interface SelectRequest {
	sentence: number;
	token: number;
	story_id?: number;
}

export interface SelectResponse {
	gloss: WordGlossResponse | null;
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
	feedback: TranslationFeedbackResponse;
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
	target_lang: string;
	native_lang: string;
	direction: string;
	level: string;
	lookup_url: string;
	chat_model: string;
	voice: string;
	ai_url: string;
	ai_key?: string;
	llm_timeout?: number;
}

export class ApiError extends Error {
	readonly status: number;
	readonly detail: string;

	constructor(status: number, detail: string) {
		super(detail !== "" ? detail : `Request failed with status ${status}`);
		this.name = "ApiError";
		this.status = status;
		this.detail = detail;
	}
}

export function errorMessage(error: unknown, fallback: string): string {
	if (error instanceof ApiError && error.detail.trim() !== "") {
		return error.detail;
	}
	return fallback;
}

async function responseDetail(response: Response): Promise<string> {
	let body: unknown;
	try {
		body = await response.json();
	} catch {
		return "";
	}
	if (isRecord(body) && body.detail !== undefined) {
		if (typeof body.detail === "string") {
			return body.detail.trim() === "" ? "" : body.detail;
		}
		if (body.detail !== null) {
			return JSON.stringify(body.detail);
		}
	}
	return "";
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
	const response = init === undefined ? await fetch(url) : await fetch(url, init);
	if (!response.ok) {
		throw new ApiError(response.status, await responseDetail(response));
	}
	return (await response.json()) as T;
}

function isRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNullableString(value: unknown): value is string | null {
	return value === null || typeof value === "string";
}

function isStringArray(value: unknown): value is string[] {
	return Array.isArray(value) && value.every((item) => typeof item === "string");
}

function isWordGloss(value: unknown): value is WordGlossResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		typeof value.surface === "string" &&
		typeof value.lemma === "string" &&
		typeof value.translation === "string" &&
		typeof value.pos === "string" &&
		isNullableString(value.pronunciation)
	);
}

function isStorySummaryResponse(value: unknown): value is StorySummaryResponse {
	if (!isRecord(value)) {
		return false;
	}
	return typeof value.id === "number" && typeof value.title === "string" && typeof value.created_at === "string";
}

function isSentenceResponse(value: unknown): value is SentenceResponse {
	if (!isRecord(value)) {
		return false;
	}
	return typeof value.index === "number" && typeof value.text === "string" && isStringArray(value.tokens);
}

function isStoryResponse(value: unknown): value is StoryResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		typeof value.id === "number" &&
		typeof value.title === "string" &&
		typeof value.target_lang === "string" &&
		typeof value.native_lang === "string" &&
		Array.isArray(value.sentences) &&
		value.sentences.every(isSentenceResponse)
	);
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
		value.stories.every(isStorySummaryResponse) &&
		(value.story === null || isStoryResponse(value.story))
	);
}

function isSelectResponse(value: unknown): value is SelectResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		(value.gloss === null || isWordGloss(value.gloss)) &&
		typeof value.word_text === "string" &&
		typeof value.sentence_text === "string" &&
		isNullableString(value.lookup_link) &&
		isNullableString(value.sentence_lookup_link) &&
		typeof value.direction === "string" &&
		isNullableString(value.audio_url)
	);
}

function isTranslationCorrectionResponse(value: unknown): value is TranslationCorrectionResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		typeof value.original === "string" &&
		typeof value.corrected === "string" &&
		typeof value.explanation === "string"
	);
}

function isTranslationFeedbackResponse(value: unknown): value is TranslationFeedbackResponse {
	if (!isRecord(value)) {
		return false;
	}
	return (
		typeof value.verdict === "string" &&
		Array.isArray(value.corrections) &&
		value.corrections.every(isTranslationCorrectionResponse)
	);
}

function isTranslationCheckResponse(value: unknown): value is TranslationCheckResponse {
	return isRecord(value) && isTranslationFeedbackResponse(value.feedback);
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
		isWordGloss(value.gloss) &&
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
	return request<unknown>(url).then(parseStoryState);
}

export async function regenerateStory(topic?: string): Promise<StoryStateResponse> {
	return request<unknown>("/api/story/regenerate", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(topic === undefined ? {} : { topic }),
	}).then(parseStoryState);
}

export async function uploadStory(file: File): Promise<StoryStateResponse> {
	const formData = new FormData();
	formData.append("story_file", file);
	return request<unknown>("/api/story/upload", {
		method: "POST",
		body: formData,
	}).then(parseStoryState);
}

export async function deleteStory(storyId: number): Promise<StoryStateResponse> {
	return request<unknown>("/api/story/delete", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ story_id: storyId }),
	}).then(parseStoryState);
}

export async function selectWord(payload: SelectRequest): Promise<SelectResponse> {
	return request<unknown>("/api/select", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	}).then(parseSelectResponse);
}

export async function checkTranslation(
	payload: TranslationCheckRequest,
): Promise<TranslationCheckResponse> {
	return request<unknown>("/api/translation/check", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	}).then(parseTranslationCheckResponse);
}

export async function fetchWordsRound(): Promise<WordsRoundResponse> {
	return request<unknown>("/api/words/round").then(parseWordsRoundResponse);
}

export async function fetchProfiles(): Promise<ProfileResponse[]> {
	return request<unknown>("/api/profiles").then(parseProfileList);
}

export async function createProfile(payload: ProfileRequest): Promise<ProfileResponse> {
	return request<unknown>("/api/profiles", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	}).then(parseProfile);
}

export async function updateProfile(
	profileId: number,
	payload: ProfileRequest,
): Promise<ProfileResponse> {
	return request<unknown>(`/api/profiles/${profileId}`, {
		method: "PUT",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(payload),
	}).then(parseProfile);
}

export async function deleteProfile(profileId: number): Promise<ProfileResponse[]> {
	return request<unknown>(`/api/profiles/${profileId}`, { method: "DELETE" }).then(
		parseProfileList,
	);
}

export async function activateProfile(profileId: number): Promise<ProfileResponse> {
	return request<unknown>(`/api/profiles/${profileId}/activate`, { method: "POST" }).then(
		parseProfile,
	);
}
