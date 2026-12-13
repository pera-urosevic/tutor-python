export type StoryState = "ready" | "generating" | "error";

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

export async function fetchStory(storyId?: number): Promise<StoryStateResponse> {
	const url = storyId === undefined ? "/api/story" : `/api/story?story_id=${storyId}`;
	const response = await fetch(url);
	if (!response.ok) {
		throw new Error(`Failed to load story: ${response.status}`);
	}
	return (await response.json()) as StoryStateResponse;
}

export async function regenerateStory(topic?: string): Promise<StoryStateResponse> {
	const response = await fetch("/api/story/regenerate", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(topic === undefined ? {} : { topic }),
	});
	if (!response.ok) {
		throw new Error(`Failed to regenerate story: ${response.status}`);
	}
	return (await response.json()) as StoryStateResponse;
}

export async function uploadStory(file: File): Promise<StoryStateResponse> {
	const formData = new FormData();
	formData.append("story_file", file);
	const response = await fetch("/api/story/upload", {
		method: "POST",
		body: formData,
	});
	if (!response.ok) {
		throw new Error(`Failed to upload story: ${response.status}`);
	}
	return (await response.json()) as StoryStateResponse;
}

export async function deleteStory(storyId: number): Promise<StoryStateResponse> {
	const response = await fetch("/api/story/delete", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ story_id: storyId }),
	});
	if (!response.ok) {
		throw new Error(`Failed to delete story: ${response.status}`);
	}
	return (await response.json()) as StoryStateResponse;
}

export async function selectWord(request: SelectRequest): Promise<SelectResponse> {
	const response = await fetch("/api/select", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(request),
	});
	if (!response.ok) {
		throw new Error(`Failed to select word: ${response.status}`);
	}
	return (await response.json()) as SelectResponse;
}

export async function checkTranslation(
	request: TranslationCheckRequest,
): Promise<TranslationCheckResponse> {
	const response = await fetch("/api/translation/check", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(request),
	});
	if (!response.ok) {
		throw new Error(`Failed to check translation: ${response.status}`);
	}
	return (await response.json()) as TranslationCheckResponse;
}
