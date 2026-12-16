import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import LandingPage from "./LandingPage";

describe("LandingPage", () => {
	afterEach(cleanup);

	it("renders the tagline and a menu with Stories and Words links", () => {
		render(<LandingPage onOpenStories={() => {}} onOpenWords={() => {}} />);

		expect(screen.getByText("Learn a language, one word at a time.")).toBeInTheDocument();
		const menu = screen.getByRole("navigation", { name: "Main" });
		expect(menu).toBeInTheDocument();
		expect(screen.getAllByRole("link")).toHaveLength(2);
		expect(screen.getByRole("link", { name: "Stories" })).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "Words" })).toBeInTheDocument();
	});

	it("calls onOpenStories once when Stories is clicked", () => {
		const onOpenStories = vi.fn();
		const onOpenWords = vi.fn();
		render(<LandingPage onOpenStories={onOpenStories} onOpenWords={onOpenWords} />);

		fireEvent.click(screen.getByRole("link", { name: "Stories" }));

		expect(onOpenStories).toHaveBeenCalledTimes(1);
		expect(onOpenWords).not.toHaveBeenCalled();
	});

	it("calls onOpenWords once when Words is clicked", () => {
		const onOpenStories = vi.fn();
		const onOpenWords = vi.fn();
		render(<LandingPage onOpenStories={onOpenStories} onOpenWords={onOpenWords} />);

		fireEvent.click(screen.getByRole("link", { name: "Words" }));

		expect(onOpenWords).toHaveBeenCalledTimes(1);
		expect(onOpenStories).not.toHaveBeenCalled();
	});
});
