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

export async function fetchStory(): Promise<StoryStateResponse> {
	const response = await fetch("/api/story");
	if (!response.ok) {
		throw new Error(`Failed to load story: ${response.status}`);
	}
	return (await response.json()) as StoryStateResponse;
}

export async function regenerateStory(): Promise<StoryStateResponse> {
	const response = await fetch("/api/story/regenerate", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({}),
	});
	if (!response.ok) {
		throw new Error(`Failed to regenerate story: ${response.status}`);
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
