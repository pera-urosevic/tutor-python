import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import {
	deferred,
	generatingState,
	okResponse,
	readyState,
	secondState,
	selectResponse,
	type FetchResponse,
} from "../test/fixtures";
import { formatStoryDate } from "./StoryHeader";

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

describe("StoryHeader", () => {
	afterEach(() => {
		cleanup();
		vi.restoreAllMocks();
		vi.unstubAllGlobals();
	});

	it("renders the masthead tagline and the story languages when a story is present", async () => {
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse({
					...readyState,
					target_lang: "de",
					native_lang: "it",
				});
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);

		await screen.findByRole("heading", { name: "Test story" });

		expect(container.querySelector(".masthead")).toBeInTheDocument();
		expect(container.querySelector(".tagline")).toHaveTextContent(
			"Read a story in your target language, one word at a time.",
		);
		expect(container.querySelector(".languages")).toHaveTextContent("fr ⇒ en");
		expect(container.querySelector(".languages")).not.toHaveTextContent("de");
	});

	it("uses the top-level languages before a story exists and renders no picker without stories", async () => {
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse({
					...generatingState,
					target_lang: "de",
					native_lang: "it",
					stories: [],
				});
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);

		expect(await screen.findByText("de ⇒ it")).toBeInTheDocument();
		expect(container.querySelector("#story-picker")).not.toBeInTheDocument();
		expect(screen.queryByLabelText("Saved stories")).not.toBeInTheDocument();
		expect(screen.queryByRole("button", { name: "Remove" })).not.toBeInTheDocument();
		expect(screen.getByRole("button", { name: "New story" })).toBeDisabled();
		expect(screen.getByRole("button", { name: "Upload story" })).toBeDisabled();
	});

	it("formats story dates with a fixed locale and time zone", () => {
		expect(formatStoryDate("2026-12-13T00:00:00")).toBe("Dec 13, 2026, 12:00 AM");
		expect(formatStoryDate("2026-12-14T09:30:00Z")).toBe("Dec 14, 2026, 9:30 AM");
	});

	it("posts the typed topic on new-story submit and shows the generating state", async () => {
		const regenerateBodies: unknown[] = [];
		const fetchMock = stubFetch(async (url, init) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/regenerate") {
				regenerateBodies.push(JSON.parse(String(init?.body ?? "{}")) as unknown);
				return okResponse(generatingState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		const topicInput = container.querySelector("#story-topic");
		expect(topicInput).toHaveAttribute("placeholder", "Describe a topic…");
		fireEvent.change(topicInput as Element, { target: { value: "space opera" } });
		fireEvent.submit(container.querySelector(".new-story-form") as Element);

		expect(await screen.findByText("Generating story...")).toBeInTheDocument();
		expect(regenerateBodies).toEqual([{ topic: "space opera" }]);
		expect(topicInput).toHaveValue("");
		expect(fetchMock).toHaveBeenCalledWith(
			"/api/story/regenerate",
			expect.objectContaining({ method: "POST", body: JSON.stringify({ topic: "space opera" }) }),
		);
		expect(screen.getByRole("button", { name: "New story" })).toBeDisabled();

		fireEvent.change(topicInput as Element, { target: { value: "second topic" } });
		fireEvent.submit(container.querySelector(".new-story-form") as Element);
		await flushAsync();
		expect(regenerateBodies).toEqual([
			{ topic: "space opera" },
			{ topic: "second topic" },
		]);
	});

	it("submits the upload as multipart FormData with the story_file field", async () => {
		const uploadInits: RequestInit[] = [];
		const fetchMock = stubFetch(async (url, init) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/upload") {
				uploadInits.push(init ?? {});
				return okResponse(generatingState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		const fileInput = container.querySelector("#story-file");
		expect(fileInput).toHaveAttribute("accept", ".txt,text/plain");
		const file = new File(["Bonjour monde."], "story.txt", { type: "text/plain" });
		fireEvent.change(fileInput as Element, { target: { files: [file] } });
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);

		expect(await screen.findByText("Generating story...")).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/story/upload", expect.anything());
		expect((fileInput as HTMLInputElement).value).toBe("");
		const uploadInit = uploadInits[0];
		expect(uploadInit?.method).toBe("POST");
		expect(uploadInit?.headers).toBeUndefined();
		expect(uploadInit?.body).toBeInstanceOf(FormData);
		expect((uploadInit?.body as FormData).get("story_file")).toBe(file);

		fireEvent.change(fileInput as Element, { target: { files: [file] } });
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);
		await flushAsync();
		expect(uploadInits).toHaveLength(2);
	});

	it("renders upload_error as the standalone alert when there is no story", async () => {
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse({
					...readyState,
					state: "ready",
					selected_story_id: null,
					story: null,
					upload_error: "Could not read that file.",
				});
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);

		const alert = await screen.findByRole("alert");
		expect(container.querySelector(".story-upload-error")).toBe(alert);
		expect(alert).toBeInTheDocument();
		expect(container.querySelector(".upload-error-text")).toHaveTextContent(
			"Could not read that file.",
		);
		expect(container.querySelector(".upload-error")).not.toBeInTheDocument();
		expect(container.querySelector("#story .story-upload-error")).toBeInTheDocument();
		expect(screen.queryByRole("heading", { name: "Test story" })).not.toBeInTheDocument();
	});

	it("renders upload_error inline when there is a story", async () => {
		stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse({ ...readyState, upload_error: "Could not read that file." });
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);

		await screen.findByRole("heading", { name: "Test story" });

		const inline = container.querySelector(".upload-error");
		expect(inline).toBeInTheDocument();
		expect(inline).toHaveAttribute("role", "alert");
		expect(inline).toHaveTextContent("Could not read that file.");
		expect(container.querySelector(".story-upload-error")).not.toBeInTheDocument();
		const heading = container.querySelector(".story-title");
		expect(
			(inline?.compareDocumentPosition(heading as Node) ?? 0) &
				Node.DOCUMENT_POSITION_FOLLOWING,
		).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
	});

	it("formats picker options, shows the disabled placeholder, and fetches the chosen story", async () => {
		const fetchMock = stubFetch(async (url) => {
			if (url === "/api/story") {
				return okResponse({ ...readyState, selected_story_id: null });
			}
			if (url === "/api/story?story_id=2") {
				return okResponse(secondState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		const select = screen.getByLabelText("Saved stories");
		expect(container.querySelector("#story-picker")).toBeInTheDocument();
		expect(select).toHaveClass("story-select");
		expect(select).toHaveValue("");
		const placeholder = screen.getByRole("option", { name: "Select a story…" });
		expect(placeholder).toBeDisabled();
		expect((placeholder as HTMLOptionElement).selected).toBe(true);
		expect(
			screen.getByRole("option", { name: "Test story · Dec 13, 2026, 12:00 AM" }),
		).toBeInTheDocument();
		expect(
			screen.getByRole("option", { name: "Second story · Dec 14, 2026, 9:30 AM" }),
		).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Remove" })).toBeDisabled();

		fireEvent.change(select, { target: { value: "2" } });

		expect(await screen.findByRole("heading", { name: "Second story" })).toBeInTheDocument();
		expect(fetchMock).toHaveBeenCalledWith("/api/story?story_id=2");
		expect(select).toHaveValue("2");
		expect(screen.getByRole("button", { name: "Remove" })).not.toBeDisabled();
	});

	it("sends nothing when the Remove confirm is cancelled", async () => {
		const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(false);
		const deleteBodies: unknown[] = [];
		stubFetch(async (url, init) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/delete") {
				deleteBodies.push(JSON.parse(String(init?.body ?? "{}")) as unknown);
				return okResponse(secondState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByRole("button", { name: "Remove" }));
		await flushAsync();

		expect(confirmSpy).toHaveBeenCalledWith("Remove this story?");
		expect(deleteBodies).toEqual([]);
		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
	});

	it("deletes on confirming Remove and shows the newest remaining story", async () => {
		const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(true);
		const deleteBodies: unknown[] = [];
		const fetchMock = stubFetch(async (url, init) => {
			if (url === "/api/story") {
				return okResponse(readyState);
			}
			if (url === "/api/story/delete") {
				deleteBodies.push(JSON.parse(String(init?.body ?? "{}")) as unknown);
				return okResponse(secondState);
			}
			throw new Error(`Unexpected fetch: ${String(url)}`);
		});
		render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		fireEvent.click(screen.getByRole("button", { name: "Remove" }));

		expect(await screen.findByRole("heading", { name: "Second story" })).toBeInTheDocument();
		expect(confirmSpy).toHaveBeenCalledWith("Remove this story?");
		expect(deleteBodies).toEqual([{ story_id: 1 }]);
		expect(fetchMock).toHaveBeenCalledWith(
			"/api/story/delete",
			expect.objectContaining({ method: "POST", body: JSON.stringify({ story_id: 1 }) }),
		);
	});

	it("disables every button during a pending upload, then restores them except Remove with no selection", async () => {
		const pendingUpload = deferred<FetchResponse>();
		stubFetch(async (url) => {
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
		const { container } = render(<App />);
		await screen.findByRole("heading", { name: "Test story" });

		const file = new File(["Bonjour monde."], "story.txt", { type: "text/plain" });
		fireEvent.change(container.querySelector("#story-file") as Element, {
			target: { files: [file] },
		});
		fireEvent.submit(container.querySelector(".upload-story-form") as Element);
		await flushAsync();

		expect(screen.getByRole("button", { name: "New story" })).toBeDisabled();
		expect(screen.getByRole("button", { name: "Upload story" })).toBeDisabled();
		expect(screen.getByRole("button", { name: "Remove" })).toBeDisabled();
		expect(container.querySelector("#story-topic")).not.toBeDisabled();
		expect(container.querySelector("#story-file")).not.toBeDisabled();
		expect(screen.getByLabelText("Saved stories")).not.toBeDisabled();

		fireEvent.click(screen.getByText("monde"));
		expect(container.querySelector("#word-0-1")).toHaveClass("selected");

		pendingUpload.resolve(okResponse({ ...readyState, selected_story_id: null }));
		await flushAsync();

		expect(screen.getByRole("heading", { name: "Test story" })).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "New story" })).not.toBeDisabled();
		expect(screen.getByRole("button", { name: "Upload story" })).not.toBeDisabled();
		expect(screen.getByRole("button", { name: "Remove" })).toBeDisabled();
		expect(screen.getByRole("option", { name: "Select a story…" })).toBeDisabled();
	});
});
