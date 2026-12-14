import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import type { SelectRequest, SelectResponse, StoryStateResponse } from "./api";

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
		sentences: [
			{ index: 0, text: "Bonjour monde.", tokens: ["Bonjour", "monde", "."] },
			{ index: 1, text: "Au revoir.", tokens: ["Au", "revoir", "."] },
		],
	},
	upload_error: null,
};

const generatingState: StoryStateResponse = {
	...readyState,
	state: "generating",
	selected_story_id: null,
	stories: [],
	story: null,
};

const errorState: StoryStateResponse = {
	...readyState,
	state: "error",
	selected_story_id: null,
	stories: [],
	story: null,
};

interface FetchResponse {
	ok: boolean;
	status: number;
	json: () => Promise<unknown>;
}

interface Deferred<T> {
	promise: Promise<T>;
	resolve: (value: T) => void;
}

function deferred<T>(): Deferred<T> {
	let resolve!: (value: T) => void;
	const promise = new Promise<T>((resolvePromise) => {
		resolve = resolvePromise;
	});
	return { promise, resolve };
}

function okResponse(payload: unknown): FetchResponse {
	return { ok: true, status: 200, json: async () => payload };
}

function selectResponse(overrides: Partial<SelectResponse> = {}): SelectResponse {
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
		...overrides,
	};
}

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

async function flushAsync(): Promise<void> {
	await act(async () => {
		for (let index = 0; index < 10; index += 1) {
			await Promise.resolve();
		}
	});
}

async function advanceTimers(milliseconds: number): Promise<void> {
	await act(async () => {
		await vi.advanceTimersByTimeAsync(milliseconds);
		for (let index = 0; index < 10; index += 1) {
			await Promise.resolve();
		}
	});
}

describe("App", () => {
	afterEach(() => {
		cleanup();
		vi.useRealTimers();
		vi.unstubAllGlobals();
		document.querySelectorAll("input, textarea, select").forEach((element) => {
			element.remove();
		});
	});

	it("renders every token and marks only the clicked word selected", async () => {
		const { fetchMock, selectRequests } = stubFetch(async () => okResponse(selectResponse()));
		const { container } = render(<App />);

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
		const { container } = render(<App />);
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
		stubFetch(async () =>
			okResponse(
				selectResponse({
					gloss: null,
					error: "Could not look up this word.",
				}),
			),
		);
		const { container } = render(<App />);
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
		const { container } = render(<App />);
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
		const { container } = render(<App />);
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
		const { container } = render(<App />);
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
		const { container } = render(<App />);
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
		const { container } = render(<App />);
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
		render(<App />);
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
		const { container } = render(<App />);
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
		await act(async () => {
			await Promise.resolve();
			await Promise.resolve();
		});

		expect(screen.getByText("second")).toBeInTheDocument();
		expect(screen.queryByText("first")).not.toBeInTheDocument();
		expect(container.querySelector(".word.selected")?.id).toBe("word-0-1");
	});

	it("shows the lookup error without links when the fetch rejects", async () => {
		stubFetch(async () => {
			throw new Error("network down");
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("Could not look up this word.")).toBeInTheDocument();

		const inspector = container.querySelector("#inspector");
		expect(inspector?.querySelectorAll("a")).toHaveLength(0);
	});

	it("shows the lookup error without links when the fetch returns non-OK", async () => {
		stubFetch(async () => ({ ok: false, status: 500, json: async () => ({}) }));
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByText("monde"));
		expect(await screen.findByText("Could not look up this word.")).toBeInTheDocument();

		const inspector = container.querySelector("#inspector");
		expect(inspector?.querySelectorAll("a")).toHaveLength(0);
		expect(container.querySelector(".word.selected")?.id).toBe("word-0-1");
	});

	it("renders the generating state with no reader or inspector", async () => {
		stubStoryFetch(async () => okResponse(generatingState));
		const { container } = render(<App />);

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
		const { container } = render(<App />);
		await flushAsync();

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

	it("stops polling on unmount", async () => {
		vi.useFakeTimers();
		const { getStoryCallCount } = stubStoryFetch(async () => okResponse(generatingState));
		const { unmount } = render(<App />);
		await flushAsync();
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
		render(<App />);
		await flushAsync();
		expect(screen.getByText("Generating story...")).toBeInTheDocument();

		await advanceTimers(2000);
		expect(getStoryCallCount()).toBe(2);
		expect(screen.getByText("Generating story...")).toBeInTheDocument();

		await advanceTimers(2000);
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(getStoryCallCount()).toBe(3);

		firstPoll.resolve(okResponse(generatingState));
		await flushAsync();
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(screen.queryByText("Generating story...")).not.toBeInTheDocument();

		await advanceTimers(4000);
		expect(getStoryCallCount()).toBe(3);
	});

	it("renders the error state with an enabled Try again button", async () => {
		stubStoryFetch(async () => okResponse(errorState));
		const { container } = render(<App />);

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
		render(<App />);
		await flushAsync();

		fireEvent.click(screen.getByRole("button", { name: "Try again" }));
		await flushAsync();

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
		render(<App />);
		await flushAsync();

		const button = screen.getByRole("button", { name: "Try again" });
		expect(button).not.toBeDisabled();
		fireEvent.click(button);
		await flushAsync();
		expect(button).toBeDisabled();

		pendingRegenerate.resolve(okResponse(generatingState));
		await flushAsync();
		expect(screen.getByText("Generating story...")).toBeInTheDocument();
		expect(screen.queryByRole("button", { name: "Try again" })).not.toBeInTheDocument();

		await advanceTimers(2000);
		expect(screen.getByRole("button", { name: "Try again" })).not.toBeDisabled();
	});
});
