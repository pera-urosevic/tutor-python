import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ProfileResponse } from "../api";
import { okResponse, type FetchResponse } from "../test/fixtures";
import Profiles from "./Profiles";

const defaultProfile: ProfileResponse = {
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

const schoolProfile: ProfileResponse = {
	...defaultProfile,
	id: 2,
	name: "School",
	is_active: false,
	target_lang: "de",
	native_lang: "en",
	voice: "de_DE",
	has_key: false,
};

interface RecordedRequest {
	url: string;
	init?: RequestInit;
}

function stubFetch(
	handler: (request: RecordedRequest) => Promise<FetchResponse> = async () =>
		okResponse([defaultProfile, schoolProfile]),
) {
	const requests: RecordedRequest[] = [];
	const fetchMock = vi.fn(async (url: unknown, init?: RequestInit) => {
		const request = { url: String(url), init };
		requests.push(request);
		return handler(request);
	});
	vi.stubGlobal("fetch", fetchMock);
	return { fetchMock, requests };
}

function bodyOf(request: RecordedRequest): Record<string, unknown> {
	return JSON.parse(String(request.init?.body ?? "{}")) as Record<string, unknown>;
}

function profileItem(name: string): HTMLElement {
	const heading = screen.getByRole("heading", { name });
	const item = heading.closest("li");
	if (item === null) {
		throw new Error(`No list item for ${name}`);
	}
	return item;
}

async function renderProfiles(handler?: (request: RecordedRequest) => Promise<FetchResponse>) {
	const stub = stubFetch(handler);
	const result = render(<Profiles />);
	await screen.findByRole("heading", { name: "Default" });
	return { ...stub, ...result };
}

describe("Profiles", () => {
	afterEach(() => {
		cleanup();
		vi.restoreAllMocks();
		vi.unstubAllGlobals();
	});

	it("lists profiles with the active badge and the redacted key state", async () => {
		await renderProfiles();

		expect(screen.getByRole("heading", { name: "Default" })).toBeInTheDocument();
		expect(screen.getByRole("heading", { name: "School" })).toBeInTheDocument();
		expect(screen.getAllByText("Active")).toHaveLength(1);
		expect(within(profileItem("Default")).getByText("Active")).toBeInTheDocument();
		expect(within(profileItem("Default")).getByText("set")).toBeInTheDocument();
		expect(within(profileItem("School")).getByText("not set")).toBeInTheDocument();
		expect(within(profileItem("Default")).getByText("fr ⇒ en")).toBeInTheDocument();
		expect(within(profileItem("Default")).getByText("default")).toBeInTheDocument();
		expect(within(profileItem("School")).getByText("de_DE")).toBeInTheDocument();
		expect(within(profileItem("Default")).getByText("300s")).toBeInTheDocument();
		expect(screen.queryByLabelText("API key")).not.toBeInTheDocument();
	});

	it("adds a profile from the form", async () => {
		const created: ProfileResponse = { ...schoolProfile, id: 3, name: "Travel" };
		const { container, requests } = await renderProfiles(async (request) => {
			if (request.url === "/api/profiles" && request.init?.method === "POST") {
				return okResponse(created);
			}
			return okResponse([defaultProfile, schoolProfile]);
		});

		fireEvent.click(screen.getByRole("button", { name: "Add profile" }));
		fireEvent.change(container.querySelector("#profile-name") as Element, {
			target: { value: "Travel" },
		});
		fireEvent.submit(container.querySelector("form") as HTMLFormElement);

		expect(await screen.findByRole("heading", { name: "Travel" })).toBeInTheDocument();
		const post = requests.find((request) => request.init?.method === "POST");
		expect(post?.url).toBe("/api/profiles");
		expect(bodyOf(post as RecordedRequest)).toEqual({
			name: "Travel",
			target_lang: "es",
			native_lang: "en",
			direction: "ltr",
			level: "intermediate",
			lookup_url: "https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}",
			chat_model: "gemma4",
			voice: "default",
			ai_url: "",
			llm_timeout: 300,
		});
		expect(screen.queryByRole("button", { name: "Save" })).not.toBeInTheDocument();
	});

	it("edits a profile, masks the key, and keeps the stored key when it is untouched", async () => {
		const { container, requests } = await renderProfiles(async (request) => {
			if (request.url === "/api/profiles/1" && request.init?.method === "PUT") {
				return okResponse({ ...defaultProfile, name: "Renamed" });
			}
			return okResponse([defaultProfile, schoolProfile]);
		});

		fireEvent.click(within(profileItem("Default")).getByRole("button", { name: "Edit" }));

		const keyInput = container.querySelector("#profile-ai_key") as HTMLInputElement;
		expect(keyInput).toHaveAttribute("type", "password");
		expect(keyInput).toHaveValue("");
		expect(keyInput).toHaveAttribute("placeholder", "Leave empty to keep the current key.");
		expect(container.querySelector("#profile-name")).toHaveValue("Default");
		expect(screen.getByLabelText("Voice")).toHaveValue("default");

		fireEvent.change(container.querySelector("#profile-name") as Element, {
			target: { value: "Renamed" },
		});
		fireEvent.change(screen.getByLabelText("Voice"), {
			target: { value: "fr_FR" },
		});
		fireEvent.submit(container.querySelector("form") as HTMLFormElement);

		expect(await screen.findByRole("heading", { name: "Renamed" })).toBeInTheDocument();
		const put = requests.find((request) => request.init?.method === "PUT");
		expect(put?.url).toBe("/api/profiles/1");
		const body = bodyOf(put as RecordedRequest);
		expect(body).toEqual({
			name: "Renamed",
			target_lang: "fr",
			native_lang: "en",
			direction: "ltr",
			level: "intermediate",
			lookup_url: "https://translate.google.com/?text={word}",
			chat_model: "gemma4",
			voice: "fr_FR",
			ai_url: "https://ai.example.test",
			llm_timeout: 300,
		});
		expect("ai_key" in body).toBe(false);
	});

	it("shows only the form while editing and returns to the list on cancel", async () => {
		await renderProfiles();

		fireEvent.click(within(profileItem("Default")).getByRole("button", { name: "Edit" }));

		expect(screen.getByRole("heading", { name: "Edit profile" })).toBeInTheDocument();
		expect(screen.queryByRole("heading", { name: "Default" })).not.toBeInTheDocument();
		expect(screen.queryByRole("button", { name: "Add profile" })).not.toBeInTheDocument();

		fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

		expect(screen.getByRole("heading", { name: "Default" })).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Add profile" })).toBeInTheDocument();
		expect(screen.queryByRole("heading", { name: "Edit profile" })).not.toBeInTheDocument();
	});

	it("shows only the form while adding and returns to the list on cancel", async () => {
		await renderProfiles();

		fireEvent.click(screen.getByRole("button", { name: "Add profile" }));

		expect(screen.getByRole("heading", { name: "Add profile" })).toBeInTheDocument();
		expect(screen.queryByRole("heading", { name: "Default" })).not.toBeInTheDocument();
		expect(screen.queryByRole("button", { name: "Add profile" })).not.toBeInTheDocument();

		fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

		expect(screen.getByRole("heading", { name: "Default" })).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Add profile" })).toBeInTheDocument();
	});

	it("sends the typed key when the key field is filled in", async () => {
		const { container, requests } = await renderProfiles(async (request) => {
			if (request.url === "/api/profiles/1" && request.init?.method === "PUT") {
				return okResponse(defaultProfile);
			}
			return okResponse([defaultProfile, schoolProfile]);
		});

		fireEvent.click(within(profileItem("Default")).getByRole("button", { name: "Edit" }));
		fireEvent.change(container.querySelector("#profile-ai_key") as Element, {
			target: { value: "new-secret" },
		});
		fireEvent.submit(container.querySelector("form") as HTMLFormElement);

		await waitFor(() => {
			const put = requests.find((request) => request.init?.method === "PUT");
			expect(put).toBeDefined();
			expect(bodyOf(put as RecordedRequest)["ai_key"]).toBe("new-secret");
		});
	});

	it("activates a profile and moves the active badge", async () => {
		const { requests } = await renderProfiles(async (request) => {
			if (request.url === "/api/profiles/2/activate") {
				return okResponse({ ...schoolProfile, is_active: true });
			}
			return okResponse([defaultProfile, schoolProfile]);
		});

		fireEvent.click(within(profileItem("School")).getByRole("button", { name: "Activate" }));

		await waitFor(() => {
			expect(within(profileItem("School")).getByText("Active")).toBeInTheDocument();
		});
		expect(within(profileItem("Default")).queryByText("Active")).not.toBeInTheDocument();
		expect(screen.getAllByText("Active")).toHaveLength(1);
		expect(requests.some((request) => request.url === "/api/profiles/2/activate")).toBe(true);
		expect(
			within(profileItem("School")).getByRole("button", { name: "Activate" }),
		).toBeDisabled();
	});

	it("asks for a focusable confirmation before deleting and cancels cleanly", async () => {
		const { requests } = await renderProfiles();

		fireEvent.click(within(profileItem("School")).getByRole("button", { name: "Delete" }));

		expect(screen.getByText("Delete profile “School”?")).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Confirm delete" })).toHaveFocus();

		fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

		expect(screen.queryByText("Delete profile “School”?")).not.toBeInTheDocument();
		expect(requests.some((request) => request.init?.method === "DELETE")).toBe(false);
	});

	it("deletes a profile after confirming", async () => {
		const { requests } = await renderProfiles(async (request) => {
			if (request.url === "/api/profiles/2" && request.init?.method === "DELETE") {
				return okResponse([defaultProfile]);
			}
			return okResponse([defaultProfile, schoolProfile]);
		});

		fireEvent.click(within(profileItem("School")).getByRole("button", { name: "Delete" }));
		fireEvent.click(screen.getByRole("button", { name: "Confirm delete" }));

		await waitFor(() => {
			expect(screen.queryByRole("heading", { name: "School" })).not.toBeInTheDocument();
		});
		expect(screen.getByRole("heading", { name: "Default" })).toBeInTheDocument();
		expect(
			requests.some(
				(request) => request.url === "/api/profiles/2" && request.init?.method === "DELETE",
			),
		).toBe(true);
	});

	it("shows a load error with the HTTP detail in the live region", async () => {
		stubFetch(async () => ({
			ok: false,
			status: 500,
			json: async () => ({ detail: "Database is unavailable." }),
		}));
		const { container } = render(<Profiles />);

		expect(await screen.findByText("Database is unavailable.")).toBeInTheDocument();
		expect(container.querySelector(".profiles-error")).toHaveAttribute("aria-live", "polite");
	});

	it("falls back to a friendly load error when the response has no detail", async () => {
		stubFetch(async () => ({ ok: false, status: 500, json: async () => ({}) }));
		const { container } = render(<Profiles />);

		expect(await screen.findByText("Could not load profiles.")).toBeInTheDocument();
		expect(container.querySelector(".profiles-error")).toHaveAttribute("aria-live", "polite");
	});

	it("shows a save error with the HTTP detail and keeps the form open", async () => {
		const { container } = await renderProfiles(async (request) => {
			if (request.init?.method === "POST") {
				return {
					ok: false,
					status: 409,
					json: async () => ({ detail: "A profile named Duplicate already exists." }),
				};
			}
			return okResponse([defaultProfile, schoolProfile]);
		});

		fireEvent.click(screen.getByRole("button", { name: "Add profile" }));
		fireEvent.change(container.querySelector("#profile-name") as Element, {
			target: { value: "Duplicate" },
		});
		fireEvent.submit(container.querySelector("form") as HTMLFormElement);

		expect(await screen.findByText("A profile named Duplicate already exists.")).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Save" })).toBeInTheDocument();
	});
});
