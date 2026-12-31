import { StrictMode } from "react";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { deferred, okResponse, type FetchResponse } from "../test/fixtures";
import Words from "./Words";

const roundOne = {
	story_id: 1,
	story_title: "El zorro",
	direction: "ltr",
	sentence_tokens: ["El", "zorro", "corre."],
	goal_index: 1,
	options: ["gato", "zorro", "casa", "perro", "mesa", "silla"],
	answer: "zorro",
	gloss: {
		surface: "zorro",
		lemma: "zorro",
		translation: "fox",
		pos: "NOUN",
		pronunciation: "ˈθor.ro",
	},
	lookup_link: "https://translate.google.com/?text=zorro",
};

const roundTwo = {
	story_id: 2,
	story_title: "Hola mundo",
	direction: "ltr",
	sentence_tokens: ["Hola", "mundo."],
	goal_index: 0,
	options: ["Hola", "gato", "casa", "perro", "mesa", "silla"],
	answer: "Hola",
	gloss: {
		surface: "Hola",
		lemma: "holá",
		translation: "hello",
		pos: "INTJ",
		pronunciation: null,
	},
	lookup_link: "https://translate.google.com/?text=Hola",
};

function stubRoundFetch(handler: (callIndex: number) => Promise<FetchResponse>) {
	let callCount = 0;
	const fetchMock = vi.fn(async (url: unknown) => {
		if (url !== "/api/words/round") {
			throw new Error(`Unexpected fetch: ${String(url)}`);
		}
		const callIndex = callCount;
		callCount += 1;
		return handler(callIndex);
	});
	vi.stubGlobal("fetch", fetchMock);
	return { fetchMock, getCallCount: () => callCount };
}

async function advanceTimers(milliseconds: number): Promise<void> {
	await act(async () => {
		await vi.advanceTimersByTimeAsync(milliseconds);
	});
}

describe("Words", () => {
	afterEach(() => {
		cleanup();
		vi.useRealTimers();
		vi.restoreAllMocks();
		vi.unstubAllGlobals();
	});

	it("renders the round label, blanked sentence, and six options", async () => {
		const pending = deferred<FetchResponse>();
		stubRoundFetch(() => pending.promise);
		render(<Words />);

		expect(screen.getByText("Round 1")).toBeInTheDocument();
		expect(screen.getByText("Loading...")).toBeInTheDocument();

		pending.resolve(okResponse(roundOne));

		expect(await screen.findByRole("button", { name: "zorro" })).toBeInTheDocument();
		expect(screen.getByText("Round 1")).toBeInTheDocument();
		const sentence = document.querySelector(".words-sentence");
		expect(sentence).toBeInTheDocument();
		expect(sentence).not.toHaveTextContent("zorro");
		expect(sentence).toHaveTextContent("El");
		expect(sentence).toHaveTextContent("corre.");
		expect(sentence?.querySelectorAll(".words-blank")).toHaveLength(1);
		expect(sentence?.querySelector(".words-blank")).toHaveTextContent("");
		expect(screen.getAllByRole("button")).toHaveLength(6);
		for (const option of roundOne.options) {
			expect(screen.getByRole("button", { name: option })).toBeInTheDocument();
		}
	});

	it("fills the blank with positive feedback on a correct choice and advances after 5000 ms", async () => {
		vi.useFakeTimers();
		const { getCallCount } = stubRoundFetch(async (callIndex) =>
			okResponse(callIndex === 0 ? roundOne : roundTwo),
		);
		render(<Words />);
		await advanceTimers(0);

		expect(screen.getByText("Round 1")).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: "zorro" }));

		const sentence = document.querySelector(".words-sentence");
		expect(sentence?.querySelector(".words-blank")).toHaveTextContent("zorro");
		expect(sentence?.querySelector(".words-blank")).toHaveClass("words-blank-correct");
		const link = screen.getByRole("link", { name: "zorro" });
		expect(link).toHaveAttribute("href", "https://translate.google.com/?text=zorro");
		expect(screen.getByText("fox")).toBeInTheDocument();
		expect(screen.getByText("ˈθor.ro")).toBeInTheDocument();
		for (const button of screen.getAllByRole("button")) {
			expect(button).toBeDisabled();
		}

		await advanceTimers(4999);
		expect(screen.getByText("Round 1")).toBeInTheDocument();
		expect(getCallCount()).toBe(1);

		await advanceTimers(1);
		expect(screen.getByText("Round 2")).toBeInTheDocument();
		expect(getCallCount()).toBe(2);
		const nextAnswer = screen.getByRole("button", { name: "Hola" });
		expect(nextAnswer).toBeInTheDocument();
		expect(nextAnswer).not.toBeDisabled();
	});

	it("renders the answer as plain text when the lookup link is null", async () => {
		stubRoundFetch(async () => okResponse({ ...roundOne, lookup_link: null }));
		const { container } = render(<Words />);

		const answer = await screen.findByRole("button", { name: "zorro" });
		fireEvent.click(answer);

		expect(screen.queryByRole("link", { name: "zorro" })).not.toBeInTheDocument();
		expect(container.querySelector(".words-answer")).toHaveTextContent("zorro");
		expect(screen.getByText("fox")).toBeInTheDocument();
		expect(screen.getByText("ˈθor.ro")).toBeInTheDocument();
	});

	it("shows the no-pronunciation fallback for a non-null gloss without pronunciation", async () => {
		stubRoundFetch(async () => okResponse(roundTwo));
		render(<Words />);

		fireEvent.click(await screen.findByRole("button", { name: "Hola" }));

		expect(screen.getByText("hello")).toBeInTheDocument();
		expect(screen.getByText("(no pronunciation)")).toBeInTheDocument();
	});

	it("shows negative feedback and disables only the wrong option", async () => {
		stubRoundFetch(async () => okResponse(roundOne));
		render(<Words />);

		const wrong = await screen.findByRole("button", { name: "gato" });
		fireEvent.click(wrong);

		expect(screen.getByText("Not quite. Try again.")).toBeInTheDocument();
		expect(wrong).toBeDisabled();
		expect(screen.getByRole("button", { name: "zorro" })).not.toBeDisabled();
		expect(screen.getByRole("button", { name: "casa" })).not.toBeDisabled();
		expect(document.querySelector(".words-blank")).toHaveTextContent("");
	});

	it("shows an error with Retry, uses the HTTP detail, and refetches the same round", async () => {
		const { getCallCount } = stubRoundFetch(async (callIndex) => {
			if (callIndex === 0) {
				return {
					ok: false,
					status: 409,
					json: async () => ({ detail: "Not enough glossed words yet." }),
				};
			}
			return okResponse(roundOne);
		});
		render(<Words />);

		expect(await screen.findByText("Not enough glossed words yet.")).toBeInTheDocument();
		expect(screen.getByText("Round 1")).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: "Retry" }));

		expect(await screen.findByRole("button", { name: "zorro" })).toBeInTheDocument();
		expect(screen.getByText("Round 1")).toBeInTheDocument();
		expect(getCallCount()).toBe(2);
		expect(screen.queryByRole("alert")).not.toBeInTheDocument();
	});

	it("ignores a stale round response resolving after a newer one", async () => {
		const first = deferred<FetchResponse>();
		const { getCallCount } = stubRoundFetch(async (callIndex) => {
			if (callIndex === 0) {
				return first.promise;
			}
			return okResponse(roundTwo);
		});
		render(
			<StrictMode>
				<Words />
			</StrictMode>,
		);

		expect(await screen.findByRole("button", { name: "Hola" })).toBeInTheDocument();
		expect(getCallCount()).toBe(2);

		await act(async () => {
			first.resolve(okResponse(roundOne));
			await new Promise((resolve) => {
				setTimeout(resolve, 0);
			});
		});

		expect(screen.getByRole("button", { name: "Hola" })).toBeInTheDocument();
		expect(screen.queryByRole("button", { name: "zorro" })).not.toBeInTheDocument();
		expect(screen.getByText("Round 1")).toBeInTheDocument();
	});

	it("does not fetch after unmounting during the auto-advance delay", async () => {
		vi.useFakeTimers();
		const { getCallCount } = stubRoundFetch(async () => okResponse(roundOne));
		const { unmount } = render(<Words />);
		await advanceTimers(0);

		fireEvent.click(screen.getByRole("button", { name: "zorro" }));
		unmount();
		await advanceTimers(5000);

		expect(getCallCount()).toBe(1);
	});
});
