import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import LandingPage from "./LandingPage";

function renderLandingPage() {
	const props = {
		onOpenStories: vi.fn(),
		onOpenWords: vi.fn(),
		onOpenProfiles: vi.fn(),
	};
	return { ...render(<LandingPage {...props} />), props };
}

describe("LandingPage", () => {
	afterEach(cleanup);

	it("renders the tagline and a menu with Stories, Words and Profiles links", () => {
		renderLandingPage();

		expect(screen.getByText("Learn a language, one word at a time.")).toBeInTheDocument();
		const menu = screen.getByRole("navigation", { name: "Main" });
		expect(menu).toBeInTheDocument();
		expect(screen.getAllByRole("link")).toHaveLength(3);
		expect(screen.getByRole("link", { name: "Stories" })).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "Words" })).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "Profiles" })).toBeInTheDocument();
	});

	it("calls onOpenStories once when Stories is clicked", () => {
		const { props } = renderLandingPage();

		fireEvent.click(screen.getByRole("link", { name: "Stories" }));

		expect(props.onOpenStories).toHaveBeenCalledTimes(1);
		expect(props.onOpenWords).not.toHaveBeenCalled();
		expect(props.onOpenProfiles).not.toHaveBeenCalled();
	});

	it("calls onOpenWords once when Words is clicked", () => {
		const { props } = renderLandingPage();

		fireEvent.click(screen.getByRole("link", { name: "Words" }));

		expect(props.onOpenWords).toHaveBeenCalledTimes(1);
		expect(props.onOpenStories).not.toHaveBeenCalled();
		expect(props.onOpenProfiles).not.toHaveBeenCalled();
	});

	it("calls onOpenProfiles once when Profiles is clicked", () => {
		const { props } = renderLandingPage();

		fireEvent.click(screen.getByRole("link", { name: "Profiles" }));

		expect(props.onOpenProfiles).toHaveBeenCalledTimes(1);
		expect(props.onOpenStories).not.toHaveBeenCalled();
		expect(props.onOpenWords).not.toHaveBeenCalled();
	});
});
