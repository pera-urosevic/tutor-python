import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { StoryStateResponse, TranslationCheckResponse } from "../api";

const readyState: StoryStateResponse = {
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

const secondState: StoryStateResponse = {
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

const feedbackResponse: TranslationCheckResponse = {
	feedback: { verdict: "Good translation.", corrections: [] },
	error: null,
};

const correctionResponse: TranslationCheckResponse = {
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

type FetchHandler = (url: unknown, init?: RequestInit) => Promise<FetchResponse>;

function stubFetch(handler: FetchHandler) {
	const fetchMock = vi.fn(handler);
	vi.stubGlobal("fetch", fetchMock);
	return fetchMock;
}

async function flushAsync(): Promise<void> {
	await act(async () => {
		for (let index = 0; index < 10; index += 1) {
			await Promise.resolve();
		}
	});
}

describe("TranslationPractice", () => {
	afterEach(() => {
		cleanup();
		vi.unstubAllGlobals();
	});

	it("renders the practice form only for a ready story", async () => {
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const ready = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		const practice = ready.container.querySelector(".translation-practice");
		expect(practice).toBeInTheDocument();
		expect(practice?.querySelector(".translation-form")).toBeInTheDocument();
		const textarea = ready.container.querySelector("#translation-input");
		expect(textarea).toHaveAttribute("rows", "6");
		expect(textarea).toHaveAttribute("dir", "auto");
		expect(textarea).toHaveAttribute("placeholder", "Type your translation here…");
		const button = screen.getByRole("button", { name: "Check" });
		expect(button).toHaveAttribute("type", "submit");
		expect(button).not.toBeDisabled();
		ready.unmount();

		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse(generatingState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const generating = render(<App />);
		expect(await screen.findByText("Generating story...")).toBeInTheDocument();
		expect(generating.container.querySelector(".translation-practice")).not.toBeInTheDocument();
		generating.unmount();

		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse(errorState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const error = render(<App />);
		expect(await screen.findByText("Could not generate a story.")).toBeInTheDocument();
		expect(error.container.querySelector(".translation-practice")).not.toBeInTheDocument();
	});

	it("posts the translation with the story id, keeps the text, and clears the old verdict while pending", async () => {
		const pending = deferred<FetchResponse>();
		const requests: Array<Record<string, unknown>> = [];
		stubFetch(async (url, init) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/translation/check") {
				requests.push(JSON.parse(String(init?.body ?? "{}")) as Record<string, unknown>);
				return requests.length === 1 ? okResponse(feedbackResponse) : pending.promise;
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		const textarea = container.querySelector("#translation-input") as HTMLTextAreaElement;
		const form = container.querySelector(".translation-form") as HTMLFormElement;

		fireEvent.change(textarea, { target: { value: "Bonjour le monde." } });
		fireEvent.submit(form);
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();
		expect(requests).toEqual([{ translation: "Bonjour le monde.", story_id: 1 }]);

		fireEvent.change(textarea, { target: { value: "Bonjour le monde!" } });
		fireEvent.submit(form);

		expect(screen.queryByText("Good translation.")).not.toBeInTheDocument();
		expect(textarea).toHaveValue("Bonjour le monde!");
		expect(container.querySelector("#translation-feedback")).toHaveClass("loading");
		expect(requests[1]).toEqual({ translation: "Bonjour le monde!", story_id: 1 });

		pending.resolve(okResponse(feedbackResponse));
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();
	});

	it("renders an error response as an alert and a verdict with the correction classes", async () => {
		const responses = [
			okResponse({ feedback: null, error: "Type a translation first." }),
			okResponse(correctionResponse),
		];
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/translation/check") {
				const next = responses.shift();
				if (next === undefined) {
					throw new Error("Unexpected translation check");
				}
				return next;
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });
		const form = container.querySelector(".translation-form") as HTMLFormElement;

		fireEvent.submit(form);

		const alert = await screen.findByRole("alert");
		expect(alert).toHaveClass("translation-error");
		expect(alert).toHaveTextContent("Type a translation first.");

		fireEvent.change(container.querySelector("#translation-input") as Element, {
			target: { value: "J'ai allé les maison." },
		});
		fireEvent.submit(form);

		const verdict = await screen.findByRole("heading", { name: "Close, but fix two things." });
		expect(verdict).toHaveClass("translation-verdict");
		expect(verdict).toHaveAttribute("dir", "auto");
		expect(screen.getByRole("heading", { name: "Corrections" })).toHaveClass(
			"translation-heading",
		);

		const items = container.querySelectorAll(".translation-correction");
		expect(items).toHaveLength(2);
		expect(items[0].querySelector(".correction-text")).toHaveTextContent(
			"J'ai allé → Je suis allé",
		);
		expect(items[0].querySelector(".correction-original")).toHaveTextContent("J'ai allé");
		expect(items[0].querySelector(".correction-corrected")).toHaveTextContent("Je suis allé");
		expect(items[0].querySelector(".correction-explanation")).toHaveTextContent(
			"Use être with aller in the passé composé.",
		);
		expect(items[1].querySelector(".correction-original")).toHaveTextContent("les maison");
		expect(items[1].querySelector(".correction-corrected")).toHaveTextContent("les maisons");
		expect(items[1].querySelector(".correction-explanation")).toHaveTextContent(
			"The noun takes a plural s after les.",
		);
	});

	it("applies the loading class while the check is pending and removes it with the result", async () => {
		const pending = deferred<FetchResponse>();
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/translation/check") {
				return pending.promise;
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.change(container.querySelector("#translation-input") as Element, {
			target: { value: "Bonjour." },
		});
		fireEvent.submit(container.querySelector(".translation-form") as Element);
		await flushAsync();

		const feedback = container.querySelector("#translation-feedback");
		expect(feedback).toHaveClass("translation-feedback", "loading");
		expect(screen.getByRole("button", { name: "Check" })).toBeDisabled();

		pending.resolve(okResponse(feedbackResponse));
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();
		expect(feedback).not.toHaveClass("loading");
		expect(screen.getByRole("button", { name: "Check" })).not.toBeDisabled();
	});

	it("clears feedback and re-enables Check when the selected story changes", async () => {
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story?story_id=2") {
				return okResponse(secondState);
			}
			if (url === "/api/translation/check") {
				return okResponse(feedbackResponse);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.change(container.querySelector("#translation-input") as Element, {
			target: { value: "Bonjour." },
		});
		fireEvent.submit(container.querySelector(".translation-form") as Element);
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();

		fireEvent.change(screen.getByLabelText("Saved stories"), { target: { value: "2" } });

		expect(await screen.findByRole("heading", { name: "Second story" })).toBeInTheDocument();
		expect(screen.queryByText("Good translation.")).not.toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Check" })).not.toBeDisabled();
		expect(container.querySelector("#translation-input")).toHaveValue("Bonjour.");
	});
});
