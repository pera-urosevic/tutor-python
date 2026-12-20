import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import HomeFab from "./HomeFab";

describe("HomeFab", () => {
	afterEach(() => {
		cleanup();
		vi.restoreAllMocks();
	});

	it("renders the home emoji with an accessible name", () => {
		render(<HomeFab onClick={() => {}} />);

		const button = screen.getByRole("button", { name: "Home" });
		expect(button).toHaveTextContent("🏡");
		expect(button).toHaveAttribute("type", "button");
	});

	it("calls onClick when clicked", () => {
		const onClick = vi.fn();
		render(<HomeFab onClick={onClick} />);

		fireEvent.click(screen.getByRole("button", { name: "Home" }));

		expect(onClick).toHaveBeenCalledTimes(1);
	});
});
