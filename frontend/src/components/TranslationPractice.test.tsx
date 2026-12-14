import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { checkTranslation, type TranslationCheckResponse } from "../api";
import { correctionResponse, deferred, feedbackResponse } from "../test/fixtures";
import TranslationPractice from "./TranslationPractice";

vi.mock("../api", async (importOriginal) => {
	const actual = await importOriginal<typeof import("../api")>();
	return { ...actual, checkTranslation: vi.fn() };
});

const checkTranslationMock = vi.mocked(checkTranslation);

function renderPractice(storyId: number | null = 1, disabled = false) {
	return render(<TranslationPractice storyId={storyId} disabled={disabled} />);
}

describe("TranslationPractice", () => {
	beforeEach(() => {
		checkTranslationMock.mockReset();
	});

	afterEach(() => {
		cleanup();
	});

	it("renders the form and disables Check when disabled", () => {
		const { container } = renderPractice(1, true);
		const textarea = container.querySelector("#translation-input");

		expect(textarea).toHaveAttribute("rows", "6");
		expect(textarea).toHaveAttribute("dir", "auto");
		expect(textarea).toHaveAttribute("placeholder", "Type your translation here…");
		const button = screen.getByRole("button", { name: "Check" });
		expect(button).toHaveAttribute("type", "submit");
		expect(button).toBeDisabled();
	});

	it("posts the translation with the story id, keeps the text, and clears the old verdict while pending", async () => {
		const pending = deferred<TranslationCheckResponse>();
		checkTranslationMock.mockResolvedValueOnce(feedbackResponse).mockReturnValueOnce(pending.promise);
		const { container } = renderPractice();
		const textarea = container.querySelector("#translation-input") as HTMLTextAreaElement;
		const form = container.querySelector(".translation-form") as HTMLFormElement;

		fireEvent.change(textarea, { target: { value: "Bonjour le monde." } });
		fireEvent.submit(form);
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();
		expect(checkTranslationMock).toHaveBeenLastCalledWith({
			translation: "Bonjour le monde.",
			story_id: 1,
		});

		fireEvent.change(textarea, { target: { value: "Bonjour le monde!" } });
		fireEvent.submit(form);

		expect(screen.queryByText("Good translation.")).not.toBeInTheDocument();
		expect(textarea).toHaveValue("Bonjour le monde!");
		expect(container.querySelector("#translation-feedback")).toHaveClass("loading");
		expect(checkTranslationMock).toHaveBeenLastCalledWith({
			translation: "Bonjour le monde!",
			story_id: 1,
		});

		pending.resolve(feedbackResponse);
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();
	});

	it("renders an error response as an alert and a verdict with the correction classes", async () => {
		checkTranslationMock
			.mockResolvedValueOnce({ feedback: null, error: "Type a translation first." })
			.mockResolvedValueOnce(correctionResponse);
		const { container } = renderPractice();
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
		const pending = deferred<TranslationCheckResponse>();
		checkTranslationMock.mockReturnValueOnce(pending.promise);
		const { container } = renderPractice();
		const button = screen.getByRole("button", { name: "Check" });

		fireEvent.change(container.querySelector("#translation-input") as Element, {
			target: { value: "Bonjour." },
		});
		fireEvent.submit(container.querySelector(".translation-form") as Element);
		await waitFor(() => {
			expect(container.querySelector("#translation-feedback")).toHaveClass("loading");
		});
		expect(button).toBeDisabled();

		pending.resolve(feedbackResponse);
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();
		expect(container.querySelector("#translation-feedback")).not.toHaveClass("loading");
		expect(button).not.toBeDisabled();
	});

	it("clears feedback and re-enables Check when the story id changes", async () => {
		checkTranslationMock.mockResolvedValue(feedbackResponse);
		const { container, rerender } = renderPractice(1);
		fireEvent.change(container.querySelector("#translation-input") as Element, {
			target: { value: "Bonjour." },
		});
		fireEvent.submit(container.querySelector(".translation-form") as Element);
		expect(await screen.findByText("Good translation.")).toBeInTheDocument();

		rerender(<TranslationPractice storyId={2} disabled={false} />);

		await waitFor(() => {
			expect(screen.queryByText("Good translation.")).not.toBeInTheDocument();
		});
		expect(screen.getByRole("button", { name: "Check" })).not.toBeDisabled();
		expect(container.querySelector("#translation-input")).toHaveValue("Bonjour.");
	});

	it("omits the story id when there is no selected story", async () => {
		checkTranslationMock.mockResolvedValue(feedbackResponse);
		const { container } = renderPractice(null);

		fireEvent.change(container.querySelector("#translation-input") as Element, {
			target: { value: "Bonjour." },
		});
		fireEvent.submit(container.querySelector(".translation-form") as Element);

		await waitFor(() => {
			expect(checkTranslationMock).toHaveBeenCalledWith({ translation: "Bonjour." });
		});
	});

	it("replaces the corrections when a second verdict arrives", async () => {
		checkTranslationMock.mockResolvedValueOnce(correctionResponse).mockResolvedValueOnce({
			feedback: {
				verdict: "Second verdict.",
				corrections: [
					{
						original: "les chien",
						corrected: "les chiens",
						explanation: "The noun takes a plural s after les.",
					},
				],
			},
			error: null,
		});
		const { container } = renderPractice();
		const form = container.querySelector(".translation-form") as HTMLFormElement;

		fireEvent.submit(form);
		expect(
			await screen.findByRole("heading", { name: "Close, but fix two things." }),
		).toBeInTheDocument();
		const firstItems = container.querySelectorAll(".translation-correction");
		expect(firstItems).toHaveLength(2);
		expect(firstItems[0]).toHaveTextContent("J'ai allé → Je suis allé");

		fireEvent.submit(form);
		expect(await screen.findByRole("heading", { name: "Second verdict." })).toBeInTheDocument();
		const secondItems = container.querySelectorAll(".translation-correction");
		expect(secondItems).toHaveLength(1);
		expect(secondItems[0]).toHaveTextContent("les chien → les chiens");
		expect(secondItems[0]).not.toBe(firstItems[0]);
	});
});
