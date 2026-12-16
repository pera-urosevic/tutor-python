import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import LandingPage from "./LandingPage";

describe("LandingPage", () => {
	afterEach(cleanup);

	it("renders a menu with only a Stories link", () => {
		render(<LandingPage onOpenStories={() => {}} />);

		const menu = screen.getByRole("navigation", { name: "Main" });
		expect(menu).toBeInTheDocument();
		expect(screen.getAllByRole("link")).toHaveLength(1);
		expect(screen.getByRole("link", { name: "Stories" })).toBeInTheDocument();
	});

	it("calls onOpenStories once when Stories is clicked", () => {
		const onOpenStories = vi.fn();
		render(<LandingPage onOpenStories={onOpenStories} />);

		fireEvent.click(screen.getByRole("link", { name: "Stories" }));

		expect(onOpenStories).toHaveBeenCalledTimes(1);
	});
});
