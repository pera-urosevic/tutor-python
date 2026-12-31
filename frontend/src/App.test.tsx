import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import type { SelectRequest, SelectResponse, StoryStateResponse } from "./api";
import {
	deferred,
	errorState,
	feedbackResponse,
	generatingState,
	idleState,
	okResponse,
	readyState,
	secondState,
	selectResponse,
	type Deferred,
	type FetchResponse,
} from "./test/fixtures";

function tokenText(sentence: number, token: number): string {
	return readyState.story?.sentences[sentence]?.tokens[token] ?? "";
}

function glossForRequest(request: SelectRequest): SelectResponse {
	const surface = tokenText(request.sentence, request.token);
	return selectResponse({
		gloss: {
			surface,
			lemma: surface,
			translation: `meaning of ${surface}`,
			pos: "noun",
			pronunciation: null,
		},
		word_text: surface,
		sentence_text: readyState.story?.sentences[request.sentence]?.text ?? "",
		lookup_link: null,
		sentence_lookup_link: null,
	});
}

function stubFetch(
	selectHandler: (request: SelectRequest) => Promise<FetchResponse>,
	storyPayload: StoryStateResponse = readyState,
) {
	const selectRequests: SelectRequest[] = [];
	const fetchMock = vi.fn(async (url: unknown, init?: RequestInit) => {
		if (url === "/api/story") {
			return okResponse(storyPayload);
		}
		if (url === "/api/select") {
			const request = JSON.parse(String(init?.body ?? "{}")) as SelectRequest;
			selectRequests.push(request);
			return selectHandler(request);
		}
		throw new Error(`Unexpected fetch: ${String(url)}`);
	});
	vi.stubGlobal("fetch", fetchMock);
	return { fetchMock, selectRequests };
}

function stubStoryFetch(
	storyHandler: (callIndex: number) => Promise<FetchResponse>,
	regenerateHandler: () => Promise<FetchResponse> = async () => okResponse(generatingState),
) {
	let storyCallCount = 0;
	const regenerateRequests: Array<Record<string, unknown>> = [];
	const fetchMock = vi.fn(async (url: unknown, init?: RequestInit) => {
		if (url === "/api/story") {
			const callIndex = storyCallCount;
			storyCallCount += 1;
			return storyHandler(callIndex);
		}
		if (url === "/api/story/regenerate") {
			regenerateRequests.push(JSON.parse(String(init?.body ?? "{}")) as Record<string, unknown>);
			return regenerateHandler();
		}
		throw new Error(`Unexpected fetch: ${String(url)}`);
	});
	vi.stubGlobal("fetch", fetchMock);
	return {
		fetchMock,
		regenerateRequests,
		getStoryCallCount: () => storyCallCount,
	};
}

async function advanceTimers(milliseconds: number): Promise<void> {
	await act(async () => {
		await vi.advanceTimersByTimeAsync(milliseconds);
	});
}

function renderStories() {
	const result = render(<App />);
	fireEvent.click(screen.getByRole("link", { name: "Stories" }));
	return result;
}

describe("App", () => {
	afterEach(() => {
		cleanup();
		vi.useRealTimers();
		vi.restoreAllMocks();
		vi.unstubAllGlobals();
		document.querySelectorAll("input, textarea, select").forEach((element) => {
			element.remove();
		});
	});

	it("shows the landing page first and does not fetch until Stories is clicked", async () => {
		const { fetchMock } = stubFetch(async () => okResponse(selectResponse()));
		const { container } = render(<App />);

		expect(screen.getByText("Learn a language, one word at a time.")).toBeInTheDocument();
		expect(screen.getByRole("navigation", { name: "Main" })).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "Stories" })).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "Words" })).toBeInTheDocument();
		expect(container.querySelector(".reader")).not.toBeInTheDocument();
		expect(fetchMock).not.toHaveBeenCalled();

		fireEvent.click(screen.getByRole("link", { name: "Stories" }));

		expect(await screen.findByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/story");
	});

	it("opens Words mode from the landing page without fetching a story", async () => {
		const round = {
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
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/words/round") {
				return okResponse(round);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		render(<App />);

		fireEvent.click(screen.getByRole("link", { name: "Words" }));

		expect(await screen.findByText("Round 1")).toBeInTheDocument();
		expect(await screen.findByRole("button", { name: "monde" })).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/words/round");
		expect(fetchMock).not.toHaveBeenCalledWith("/api/story");
	});

	it("opens the profiles page from the landing page", async () => {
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
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/profiles") {
				return okResponse([profile]);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		render(<App />);

		fireEvent.click(screen.getByRole("link", { name: "Profiles" }));

		expect(await screen.findByRole("heading", { name: "Profiles" })).toBeInTheDocument();
		expect(await screen.findByRole("heading", { name: "Default" })).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/profiles");
		expect(fetchMock).not.toHaveBeenCalledWith("/api/story");
	});

	it("renders every token and marks only the clicked word selected", async () => {
		const { fetchMock, selectRequests } = stubFetch(async () => okResponse(selectResponse()));
		const { container } = renderStories();

		expect(await screen.findByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/story");

		const reader = container.querySelector(".reader");
		expect(reader).toHaveAttribute("dir", "ltr");
		expect(container.querySelectorAll(".reader .sentence")).toHaveLength(2);

		const expectedTokens: Array<[string, string]> = [
			["word-0-0", "Bonjour"],
			["word-0-1", "monde"],
			["word-0-2", "."],
			["word-1-0", "Au"],
			["word-1-1", "revoir"],
			["word-1-2", "."],
		];
		for (const [id, text] of expectedTokens) {
			const word = container.querySelector(`#${id}`);
			expect(word).toBeInTheDocument();
			expect(word).toHaveTextContent(text);
		}

		const clicked = container.querySelector("#word-0-1");
		expect(clicked).toHaveAttribute("data-sentence", "0");
		expect(clicked).toHaveAttribute("data-token", "1");
		expect(clicked).toHaveAttribute("data-story", "1");
		expect(container.querySelectorAll(".word.selected")).toHaveLength(0);
		expect(screen.getByText("Select a word")).toBeInTheDocument();

		fireEvent.click(screen.getByText("monde"));

		expect(clicked).toHaveClass("word selected");
		expect(container.querySelectorAll(".word.selected")).toHaveLength(1);
		expect(await screen.findByText("world")).toBeInTheDocument();
		expect(selectRequests).toEqual([{ sentence: 0, token: 1, story_id: 1 }]);
	});

	it("renders a gloss response as inspector.html does", async () => {
		stubFetch(async () => okResponse(selectResponse()));
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("world")).toBeInTheDocument();

		const heading = screen.getByRole("heading", { name: "monde" });
		expect(heading).toHaveAttribute("dir", "ltr");
		const wordLink = screen.getByRole("link", { name: "monde" });
		expect(wordLink).toHaveAttribute("href", "https://example.test/lookup/monde");
		expect(wordLink).toHaveAttribute("target", "_blank");
		expect(wordLink).toHaveAttribute("rel", "noopener noreferrer");

		const inspector = container.querySelector("#inspector");
		expect(inspector?.querySelector(".inspector-translation")).toHaveTextContent("world");
		expect(inspector?.querySelectorAll(".inspector-details dt")).toHaveLength(3);
		expect(
			Array.from(inspector?.querySelectorAll(".inspector-details dd") ?? []).map(
				(item) => item.textContent,
			),
		).toEqual(["monde", "noun", "(no pronunciation)"]);

		const sentenceLink = screen.getByRole("link", { name: "Bonjour monde." });
		expect(sentenceLink).toHaveAttribute(
			"href",
			"https://example.test/lookup/Bonjour%20monde.",
		);
		expect(sentenceLink).toHaveAttribute("target", "_blank");
		expect(sentenceLink).toHaveAttribute("rel", "noopener noreferrer");
	});

	it("renders a miss response with the error text and word and sentence links", async () => {
		stubFetch(async () => okResponse(selectResponse({ gloss: null })));
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("Could not look up this word.")).toBeInTheDocument();

		const inspector = container.querySelector("#inspector");
		expect(inspector?.querySelector(".inspector-error")).toHaveAttribute("role", "alert");
		expect(screen.getByRole("link", { name: "monde" })).toHaveAttribute(
			"href",
			"https://example.test/lookup/monde",
		);
		expect(screen.getByRole("link", { name: "Bonjour monde." })).toBeInTheDocument();
	});

	it("shows the loading class while a lookup is in flight, keeping the previous content", async () => {
		const pending = deferred<FetchResponse>();
		stubFetch(() => pending.promise);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));

		const inspector = container.querySelector("#inspector");
		expect(inspector).toHaveClass("loading");
		expect(screen.getByText("Select a word")).toBeInTheDocument();

		pending.resolve(okResponse(selectResponse()));
		expect(await screen.findByText("world")).toBeInTheDocument();
		expect(inspector).not.toHaveClass("loading");
	});

	it("omits story_id from the select request when no story is selected", async () => {
		const { selectRequests } = stubFetch(
			async () => okResponse(selectResponse()),
			{ ...readyState, selected_story_id: null },
		);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		expect(container.querySelector("#word-0-1")).not.toHaveAttribute("data-story");

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("world")).toBeInTheDocument();
		expect(selectRequests).toEqual([{ sentence: 0, token: 1 }]);
	});

	it("clears the word selection when a new story state is applied", async () => {
		const secondStoryState: StoryStateResponse = {
			...readyState,
			story:
				readyState.story === null
					? null
					: { ...readyState.story, title: "Second story" },
		};
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/select") {
				return okResponse(selectResponse());
			}
			if (url === "/api/story/regenerate") {
				return okResponse(secondStoryState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("world")).toBeInTheDocument();
		expect(container.querySelector(".word.selected")?.id).toBe("word-0-1");

		fireEvent.click(screen.getByRole("button", { name: "New story" }));

		expect(await screen.findByRole("heading", { name: "Second story" })).toBeInTheDocument();
		expect(screen.getByText("Select a word")).toBeInTheDocument();
		expect(container.querySelector(".word.selected")).toBeNull();
	});

	it("moves the selection with arrows and n/p with wrap-around, clears with Escape, and ignores keys from text entries", async () => {
		const { selectRequests } = stubFetch(async (request) => okResponse(glossForRequest(request)));
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		const selectedId = () => container.querySelector(".word.selected")?.id ?? null;
		expect(selectedId()).toBeNull();

		fireEvent.keyDown(document.body, { key: "ArrowRight" });
		expect(selectedId()).toBe("word-0-0");
		expect(await screen.findByText("meaning of Bonjour")).toBeInTheDocument();

		fireEvent.keyDown(document.body, { key: "ArrowRight" });
		expect(selectedId()).toBe("word-0-1");
		expect(await screen.findByText("meaning of monde")).toBeInTheDocument();

		fireEvent.keyDown(document.body, { key: "ArrowLeft" });
		expect(selectedId()).toBe("word-0-0");
		expect(await screen.findByText("meaning of Bonjour")).toBeInTheDocument();

		fireEvent.keyDown(document.body, { key: "ArrowLeft" });
		expect(selectedId()).toBe("word-1-2");
		expect(await screen.findByText("meaning of .")).toBeInTheDocument();

		fireEvent.keyDown(document.body, { key: "ArrowRight" });
		expect(selectedId()).toBe("word-0-0");
		expect(await screen.findByText("meaning of Bonjour")).toBeInTheDocument();

		fireEvent.keyDown(document.body, { key: "n" });
		expect(selectedId()).toBe("word-0-1");
		expect(await screen.findByText("meaning of monde")).toBeInTheDocument();

		fireEvent.keyDown(document.body, { key: "p" });
		expect(selectedId()).toBe("word-0-0");
		expect(await screen.findByText("meaning of Bonjour")).toBeInTheDocument();

		const requestCount = selectRequests.length;
		fireEvent.keyDown(document.body, { key: "Escape" });
		expect(selectedId()).toBeNull();
		expect(await screen.findByText("Select a word")).toBeInTheDocument();
		expect(selectRequests).toHaveLength(requestCount);

		const input = document.createElement("input");
		document.body.appendChild(input);
		const textarea = document.createElement("textarea");
		document.body.appendChild(textarea);
		fireEvent.keyDown(input, { key: "ArrowRight" });
		fireEvent.keyDown(textarea, { key: "ArrowRight" });
		expect(selectedId()).toBeNull();
		expect(selectRequests).toHaveLength(requestCount);
		input.remove();
		textarea.remove();
	});

	it("ignores shortcuts with ctrl, meta, or alt modifiers", async () => {
		const { selectRequests } = stubFetch(async (request) => okResponse(glossForRequest(request)));
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.keyDown(document.body, { key: "ArrowRight" });
		expect(container.querySelector(".word.selected")?.id).toBe("word-0-0");
		expect(await screen.findByText("meaning of Bonjour")).toBeInTheDocument();
		const requestCount = selectRequests.length;

		expect(fireEvent.keyDown(document.body, { key: "ArrowRight", ctrlKey: true })).toBe(true);
		expect(fireEvent.keyDown(document.body, { key: "n", metaKey: true })).toBe(true);
		expect(fireEvent.keyDown(document.body, { key: "p", altKey: true })).toBe(true);
		expect(container.querySelector(".word.selected")?.id).toBe("word-0-0");
		expect(selectRequests).toHaveLength(requestCount);
	});

	it("handles Escape even when the story has no words", async () => {
		const emptyStoryState: StoryStateResponse = {
			...readyState,
			story: readyState.story === null ? null : { ...readyState.story, sentences: [] },
		};
		stubFetch(async () => okResponse(selectResponse()), emptyStoryState);
		renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		expect(fireEvent.keyDown(document.body, { key: "Escape" })).toBe(false);
	});

	it("ignores stale lookup responses resolving out of order", async () => {
		const pendingLookups: Array<Deferred<FetchResponse>> = [];
		stubFetch(() => {
			const pending = deferred<FetchResponse>();
			pendingLookups.push(pending);
			return pending.promise;
		});
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("Bonjour"));
		fireEvent.click(screen.getByText("monde"));
		expect(pendingLookups).toHaveLength(2);

		pendingLookups[1].resolve(
			okResponse(
				selectResponse({
					gloss: {
						surface: "monde",
						lemma: "monde",
						translation: "second",
						pos: "noun",
						pronunciation: null,
					},
				}),
			),
		);
		expect(await screen.findByText("second")).toBeInTheDocument();

		pendingLookups[0].resolve(
			okResponse(
				selectResponse({
					gloss: {
						surface: "Bonjour",
						lemma: "Bonjour",
						translation: "first",
						pos: "noun",
						pronunciation: null,
					},
					word_text: "Bonjour",
				}),
			),
		);
		// One macrotask boundary drains every pending promise, so the stale
		// response has been handled by the time we assert it changed nothing.
		await act(async () => {
			await new Promise((resolve) => {
				setTimeout(resolve, 0);
			});
		});

		expect(screen.getByText("second")).toBeInTheDocument();
		expect(screen.queryByText("first")).not.toBeInTheDocument();
		expect(container.querySelector(".word.selected")?.id).toBe("word-0-1");
	});

	it("shows the lookup error without links when the fetch rejects", async () => {
		stubFetch(async () => {
			throw new Error("network down");
		});
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("Could not look up this word.")).toBeInTheDocument();

		const inspector = container.querySelector("#inspector");
		expect(inspector?.querySelectorAll("a")).toHaveLength(0);
	});

	it("shows the lookup error without links when the fetch returns non-OK", async () => {
		stubFetch(async () => ({ ok: false, status: 500, json: async () => ({}) }));
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("Could not look up this word.")).toBeInTheDocument();

		const inspector = container.querySelector("#inspector");
		expect(inspector?.querySelectorAll("a")).toHaveLength(0);
		expect(container.querySelector(".word.selected")?.id).toBe("word-0-1");
	});

	it("renders the generating state with no reader or inspector", async () => {
		stubStoryFetch(async () => okResponse(generatingState));
		const { container } = renderStories();

		expect(await screen.findByText("Generating story...")).toBeInTheDocument();
		expect(container.querySelector(".generating")).toBeInTheDocument();
		expect(container.querySelector(".generating-text")).toHaveTextContent("Generating story...");
		expect(container.querySelectorAll(".word")).toHaveLength(0);
		expect(container.querySelector(".reader")).not.toBeInTheDocument();
		expect(container.querySelector("#inspector")).not.toBeInTheDocument();
	});

	it("polls GET /api/story every 2000 ms while generating and stops after ready", async () => {
		vi.useFakeTimers();
		const payloads = [generatingState, generatingState, readyState];
		const { getStoryCallCount } = stubStoryFetch(async (callIndex) =>
			okResponse(payloads[Math.min(callIndex, payloads.length - 1)]),
		);
		const { container } = renderStories();
		await advanceTimers(0);

		expect(screen.getByText("Generating story...")).toBeInTheDocument();
		expect(getStoryCallCount()).toBe(1);

		await advanceTimers(1999);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();
		expect(getStoryCallCount()).toBe(1);

		await advanceTimers(1);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();
		expect(getStoryCallCount()).toBe(2);

		await advanceTimers(2000);
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(screen.getByText("Select a word")).toBeInTheDocument();
		expect(container.querySelectorAll(".word.selected")).toHaveLength(0);
		expect(getStoryCallCount()).toBe(3);

		await advanceTimers(10000);
		expect(getStoryCallCount()).toBe(3);
	});

	it("shows the empty state for an idle initial state without auto-generating", async () => {
		const { fetchMock, regenerateRequests } = stubStoryFetch(async () => okResponse(idleState));
		renderStories();

		expect(await screen.findByText(/No story to show yet/)).toBeInTheDocument();
		expect(regenerateRequests).toEqual([]);
		expect(fetchMock).not.toHaveBeenCalledWith("/api/story/regenerate", expect.anything());
	});

	it("starts generation only when New story is pressed from idle", async () => {
		vi.useFakeTimers();
		const payloads = [idleState, generatingState];
		const { regenerateRequests, getStoryCallCount } = stubStoryFetch(async (callIndex) =>
			okResponse(payloads[Math.min(callIndex, payloads.length - 1)]),
		);
		renderStories();
		await advanceTimers(0);

		expect(regenerateRequests).toEqual([]);
		expect(getStoryCallCount()).toBe(1);

		fireEvent.click(screen.getByRole("button", { name: "New story" }));
		await advanceTimers(0);

		expect(regenerateRequests).toEqual([{ topic: "" }]);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();
		expect(getStoryCallCount()).toBe(1);

		await advanceTimers(2000);
		expect(getStoryCallCount()).toBe(2);
	});

	it("stops polling on unmount", async () => {
		vi.useFakeTimers();
		const { getStoryCallCount } = stubStoryFetch(async () => okResponse(generatingState));
		const { unmount } = renderStories();
		await advanceTimers(0);
		expect(getStoryCallCount()).toBe(1);

		unmount();
		await advanceTimers(10000);
		expect(getStoryCallCount()).toBe(1);
	});

	it("ignores a stale poll response arriving after a newer poll applied the ready story", async () => {
		vi.useFakeTimers();
		const firstPoll = deferred<FetchResponse>();
		const { getStoryCallCount } = stubStoryFetch(async (callIndex) => {
			if (callIndex === 1) {
				return firstPoll.promise;
			}
			if (callIndex === 2) {
				return okResponse(readyState);
			}
			return okResponse(generatingState);
		});
		renderStories();
		await advanceTimers(0);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();

		await advanceTimers(2000);
		expect(getStoryCallCount()).toBe(2);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();

		await advanceTimers(2000);
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(getStoryCallCount()).toBe(3);

		firstPoll.resolve(okResponse(generatingState));
		await advanceTimers(0);
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(screen.queryByText("Generating story...")).not.toBeInTheDocument();

		await advanceTimers(4000);
		expect(getStoryCallCount()).toBe(3);
	});

	it("renders the error state with an enabled Try again button", async () => {
		stubStoryFetch(async () => okResponse(errorState));
		const { container } = renderStories();

		const button = await screen.findByRole("button", { name: "Try again" });
		expect(container.querySelector(".story-error")).toHaveAttribute("role", "alert");
		expect(container.querySelector(".story-error-text")).toHaveTextContent(
			"Could not generate a story.",
		);
		expect(container.querySelector(".story-retry")).toHaveTextContent("Try again");
		expect(button).toHaveAttribute("type", "button");
		expect(button).not.toBeDisabled();
		expect(container.querySelectorAll(".word")).toHaveLength(0);
	});

	it("posts {} to regenerate on Try again, shows generating, and resumes polling", async () => {
		vi.useFakeTimers();
		const { fetchMock, regenerateRequests, getStoryCallCount } = stubStoryFetch(
			async (callIndex) => okResponse(callIndex === 0 ? errorState : readyState),
		);
		renderStories();
		await advanceTimers(0);

		fireEvent.click(screen.getByRole("button", { name: "Try again" }));
		await advanceTimers(0);

		expect(regenerateRequests).toEqual([{}]);
		expect(fetchMock).toHaveBeenCalledWith(
			"/api/story/regenerate",
			expect.objectContaining({ method: "POST", body: "{}" }),
		);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();

		await advanceTimers(2000);
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(getStoryCallCount()).toBe(2);

		await advanceTimers(4000);
		expect(getStoryCallCount()).toBe(2);
	});

	it("disables Try again while a regenerate request is pending and during the generating window", async () => {
		vi.useFakeTimers();
		const pendingRegenerate = deferred<FetchResponse>();
		stubStoryFetch(
			async () => okResponse(errorState),
			() => pendingRegenerate.promise,
		);
		renderStories();
		await advanceTimers(0);

		const button = screen.getByRole("button", { name: "Try again" });
		expect(button).not.toBeDisabled();
		fireEvent.click(button);
		await advanceTimers(0);
		expect(button).toBeDisabled();

		pendingRegenerate.resolve(okResponse(generatingState));
		await advanceTimers(0);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();
		expect(screen.queryByRole("button", { name: "Try again" })).not.toBeInTheDocument();

		await advanceTimers(2000);
		expect(screen.getByRole("button", { name: "Try again" })).not.toBeDisabled();
	});

	it("prefers the story languages over the top-level ones", async () => {
		stubFetch(async () => okResponse(selectResponse()), {
			...readyState,
			target_lang: "de",
			native_lang: "it",
		});
		renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		expect(screen.getByText("fr ⇒ en")).toBeInTheDocument();
		expect(screen.queryByText("de ⇒ it")).not.toBeInTheDocument();
	});

	it("uses the top-level languages when there is no story", async () => {
		stubFetch(async () => okResponse(selectResponse()), {
			...generatingState,
			target_lang: "de",
			native_lang: "it",
		});
		renderStories();

		expect(await screen.findByText("de ⇒ it")).toBeInTheDocument();
	});

	it("posts the typed topic when a new story is requested", async () => {
		const { regenerateRequests } = stubStoryFetch(
			async () => okResponse(readyState),
			async () => okResponse(readyState),
		);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.change(container.querySelector("#story-topic") as Element, {
			target: { value: "space opera" },
		});
		fireEvent.submit(container.querySelector(".new-story-form") as Element);

		await waitFor(() => {
			expect(regenerateRequests).toEqual([{ topic: "space opera" }]);
		});
	});

	it("uploads the chosen file as multipart FormData", async () => {
		let uploadInit: RequestInit | undefined;
		const fetchMock = vi.fn(async (url: unknown, init?: RequestInit) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/upload") {
				uploadInit = init;
				return okResponse(readyState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		const file = new File(["Bonjour monde."], "story.txt", { type: "text/plain" });
		fireEvent.change(container.querySelector("#story-file") as Element, {
			target: { files: [file] },
		});
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);

		await waitFor(() => {
			expect(uploadInit).toBeDefined();
		});
		expect(fetchMock).toHaveBeenCalledWith("/api/story/upload", expect.anything());
		expect(uploadInit?.method).toBe("POST");
		expect(uploadInit?.headers).toBeUndefined();
		expect(uploadInit?.body).toBeInstanceOf(FormData);
		expect((uploadInit?.body as FormData).get("story_file")).toBe(file);
	});

	it("fetches the story chosen in the picker", async () => {
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/story") {
				return okResponse({ ...readyState, selected_story_id: null });
			}
			if (url === "/api/story?story_id=2") {
				return okResponse(secondState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.change(screen.getByLabelText("Saved stories"), { target: { value: "2" } });

		expect(await screen.findByRole("heading", { name: "Second story" })).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/story?story_id=2");
	});

	it("does not delete when Remove is cancelled", async () => {
		const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(false);
		const deleteBodies: unknown[] = [];
		const fetchMock = vi.fn(async (url: unknown, init?: RequestInit) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/delete") {
				deleteBodies.push(JSON.parse(String(init?.body ?? "{}")) as unknown);
				return okResponse(secondState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByRole("button", { name: "Remove" }));
		await waitFor(() => {
			expect(confirmSpy).toHaveBeenCalledWith("Remove this story?");
		});

		expect(deleteBodies).toEqual([]);
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
	});

	it("deletes the selected story after confirming Remove", async () => {
		vi.spyOn(window, "confirm").mockReturnValue(true);
		const deleteBodies: unknown[] = [];
		const fetchMock = vi.fn(async (url: unknown, init?: RequestInit) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/delete") {
				deleteBodies.push(JSON.parse(String(init?.body ?? "{}")) as unknown);
				return okResponse(secondState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByRole("button", { name: "Remove" }));

		expect(await screen.findByRole("heading", { name: "Second story" })).toBeInTheDocument();
		expect(deleteBodies).toEqual([{ story_id: 1 }]);
		expect(fetchMock).toHaveBeenCalledWith(
			"/api/story/delete",
			expect.objectContaining({ method: "POST", body: JSON.stringify({ story_id: 1 }) }),
		);
	});

	it("keeps an upload error local to the view when there is no story", async () => {
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/story") {
				return okResponse(idleState);
			}
			if (url === "/api/story/upload") {
				return { ok: false, status: 400, json: async () => ({ detail: "Unsupported file." }) };
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		const { container } = renderStories();
		await screen.findByText(/No story to show yet/);

		const file = new File(["Bad"], "story.pdf", { type: "application/pdf" });
		fireEvent.change(container.querySelector("#story-file") as Element, {
			target: { files: [file] },
		});
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);

		const alert = await screen.findByRole("alert");
		expect(container.querySelector(".upload-error")).toBe(alert);
		expect(alert).toHaveTextContent("Unsupported file.");
		expect(container).toHaveTextContent(
			"No story to show yet. Press New story or upload a story.",
		);
		expect(screen.queryByRole("heading", { name: "Test story" })).not.toBeInTheDocument();
	});

	it("renders a local upload error above an existing story", async () => {
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/upload") {
				return { ok: false, status: 413, json: async () => ({ detail: "Story is too long." }) };
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		const file = new File(["Un mot."], "story.txt", { type: "text/plain" });
		fireEvent.change(container.querySelector("#story-file") as Element, {
			target: { files: [file] },
		});
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);

		const inline = await screen.findByRole("alert");
		expect(container.querySelector(".upload-error")).toBe(inline);
		expect(inline).toHaveTextContent("Story is too long.");
		const heading = container.querySelector(".story-title");
		expect(
			(inline.compareDocumentPosition(heading as Node) ?? 0) &
				Node.DOCUMENT_POSITION_FOLLOWING,
		).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
	});

	it("disables the story buttons during a pending upload", async () => {
		const pendingUpload = deferred<FetchResponse>();
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/upload") {
				return pendingUpload.promise;
			}
			if (url === "/api/select") {
				return okResponse(selectResponse());
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		const file = new File(["Bonjour monde."], "story.txt", { type: "text/plain" });
		fireEvent.change(container.querySelector("#story-file") as Element, {
			target: { files: [file] },
		});
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);
		await waitFor(() => {
			expect(screen.getByRole("button", { name: "New story" })).toBeDisabled();
		});

		expect(screen.getByRole("button", { name: "Upload story" })).toBeDisabled();
		expect(screen.getByRole("button", { name: "Remove" })).toBeDisabled();
		expect(container.querySelector("#story-topic")).not.toBeDisabled();
		expect(container.querySelector("#story-file")).not.toBeDisabled();
		expect(screen.getByLabelText("Saved stories")).not.toBeDisabled();

		fireEvent.click(screen.getByText("monde"));
		expect(container.querySelector("#word-0-1")).toHaveClass("selected");

		pendingUpload.resolve(okResponse({ ...readyState, selected_story_id: null }));
		await waitFor(() => {
			expect(screen.getByRole("button", { name: "New story" })).not.toBeDisabled();
		});

		expect(screen.getByRole("button", { name: "Upload story" })).not.toBeDisabled();
		expect(screen.getByRole("button", { name: "Remove" })).toBeDisabled();
		expect(screen.getByRole("option", { name: "Select a story…" })).toBeDisabled();
	});

	it("renders the translation practice only for a ready story", async () => {
		stubFetch(async () => okResponse(selectResponse()));
		const ready = renderStories();
		await screen.findByRole("heading", { name: "Test story" });
		expect(ready.container.querySelector(".translation-practice")).toBeInTheDocument();
		ready.unmount();

		stubFetch(async () => okResponse(selectResponse()), generatingState);
		const generating = renderStories();
		expect(await screen.findByText("Generating story...")).toBeInTheDocument();
		expect(generating.container.querySelector(".translation-practice")).not.toBeInTheDocument();
		generating.unmount();

		stubFetch(async () => okResponse(selectResponse()), errorState);
		const error = renderStories();
		expect(await screen.findByText("Could not generate a story.")).toBeInTheDocument();
		expect(error.container.querySelector(".translation-practice")).not.toBeInTheDocument();
	});

	it("submits the translation with the selected story id", async () => {
		const translationRequests: unknown[] = [];
		const fetchMock = vi.fn(async (url: unknown, init?: RequestInit) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/translation/check") {
				translationRequests.push(JSON.parse(String(init?.body ?? "{}")) as unknown);
				return okResponse(feedbackResponse);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		const { container } = renderStories();
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.change(container.querySelector("#translation-input") as Element, {
			target: { value: "Bonjour le monde." },
		});
		fireEvent.submit(container.querySelector(".translation-form") as Element);

		expect(await screen.findByText("Good translation.")).toBeInTheDocument();
		expect(translationRequests).toEqual([
			{ translation: "Bonjour le monde.", story_id: 1 },
		]);
	});

	it("shows the home FAB outside the landing page and returns home when clicked", async () => {
		const fetchMock = vi.fn(async (url: unknown) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/words/round") {
				return okResponse({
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
					lookup_link: null,
				});
			}
			if (url === "/api/profiles") {
				return okResponse([]);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		vi.stubGlobal("fetch", fetchMock);
		render(<App />);

		expect(screen.queryByRole("button", { name: "Home" })).not.toBeInTheDocument();

		fireEvent.click(screen.getByRole("link", { name: "Stories" }));
		expect(await screen.findByRole("heading", { name: "Test story" })).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: "Home" }));
		expect(screen.getByRole("link", { name: "Stories" })).toBeInTheDocument();

		fireEvent.click(screen.getByRole("link", { name: "Words" }));
		expect(await screen.findByText("Round 1")).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: "Home" }));
		expect(screen.getByRole("link", { name: "Stories" })).toBeInTheDocument();

		fireEvent.click(screen.getByRole("link", { name: "Profiles" }));
		expect(await screen.findByText("No profiles yet.")).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: "Home" }));
		expect(screen.getByRole("link", { name: "Stories" })).toBeInTheDocument();
	});
});
