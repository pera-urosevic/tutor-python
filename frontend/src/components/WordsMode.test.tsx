import { StrictMode } from "react";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { deferred, okResponse, type FetchResponse } from "../test/fixtures";
import WordsMode from "./WordsMode";

const roundOne = {
	story_id: 1,
	story_title: "El zorro",
	direction: "ltr",
	sentence_tokens: ["El", "zorro", "corre."],
	goal_index: 1,
	options: ["gato", "zorro", "casa", "perro", "mesa", "silla"],
	answer: "zorro",
};

const roundTwo = {
	story_id: 2,
	story_title: "Hola mundo",
	direction: "ltr",
	sentence_tokens: ["Hola", "mundo."],
	goal_index: 0,
	options: ["Hola", "gato", "casa", "perro", "mesa", "silla"],
	answer: "Hola",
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

describe("WordsMode", () => {
	afterEach(() => {
		cleanup();
		vi.useRealTimers();
		vi.restoreAllMocks();
		vi.unstubAllGlobals();
	});

	it("renders the round label, blanked sentence, and six options", async () => {
		const pending = deferred<FetchResponse>();
		stubRoundFetch(() => pending.promise);
		render(<WordsMode />);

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

	it("fills the blank with positive feedback on a correct choice and advances after 1000 ms", async () => {
		vi.useFakeTimers();
		const { getCallCount } = stubRoundFetch(async (callIndex) =>
			okResponse(callIndex === 0 ? roundOne : roundTwo),
		);
		render(<WordsMode />);
		await advanceTimers(0);

		expect(screen.getByText("Round 1")).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: "zorro" }));

		const sentence = document.querySelector(".words-sentence");
		expect(sentence?.querySelector(".words-blank")).toHaveTextContent("zorro");
		expect(sentence?.querySelector(".words-blank")).toHaveClass("words-blank-correct");
		expect(screen.getByText("Correct!")).toBeInTheDocument();
		for (const button of screen.getAllByRole("button")) {
			expect(button).toBeDisabled();
		}

		await advanceTimers(999);
		expect(screen.getByText("Round 1")).toBeInTheDocument();
		expect(getCallCount()).toBe(1);

		await advanceTimers(1);
		expect(screen.getByText("Round 2")).toBeInTheDocument();
		expect(getCallCount()).toBe(2);
		const nextAnswer = screen.getByRole("button", { name: "Hola" });
		expect(nextAnswer).toBeInTheDocument();
		expect(nextAnswer).not.toBeDisabled();
	});

	it("shows negative feedback and disables only the wrong option", async () => {
		stubRoundFetch(async () => okResponse(roundOne));
		render(<WordsMode />);

		const wrong = await screen.findByRole("button", { name: "gato" });
		fireEvent.click(wrong);

		expect(screen.getByText("Not quite. Try again.")).toBeInTheDocument();
		expect(wrong).toBeDisabled();
		expect(screen.getByRole("button", { name: "zorro" })).not.toBeDisabled();
		expect(screen.getByRole("button", { name: "casa" })).not.toBeDisabled();
		expect(document.querySelector(".words-blank")).toHaveTextContent("");
	});

	it("shows an error with Retry and refetches the same round", async () => {
		const { getCallCount } = stubRoundFetch(async (callIndex) => {
			if (callIndex === 0) {
				return { ok: false, status: 500, json: async () => ({}) };
			}
			return okResponse(roundOne);
		});
		render(<WordsMode />);

		expect(await screen.findByText("Could not load a Words round.")).toBeInTheDocument();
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
				<WordsMode />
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
		const { unmount } = render(<WordsMode />);
		await advanceTimers(0);

		fireEvent.click(screen.getByRole("button", { name: "zorro" }));
		unmount();
		await advanceTimers(1000);

		expect(getCallCount()).toBe(1);
	});
});
