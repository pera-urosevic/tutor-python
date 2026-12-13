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

export async function fetchStory(): Promise<StoryStateResponse> {
	const response = await fetch("/api/story");
	if (!response.ok) {
		throw new Error(`Failed to load story: ${response.status}`);
	}
	return (await response.json()) as StoryStateResponse;
}
