import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import ErrorBoundary from "./ErrorBoundary";

function ThrowingChild(): never {
	throw new Error("boom");
}

describe("ErrorBoundary", () => {
	afterEach(() => {
		cleanup();
		vi.restoreAllMocks();
	});

	it("renders children when nothing throws", () => {
		render(
			<ErrorBoundary>
				<p>All good</p>
			</ErrorBoundary>,
		);

		expect(screen.getByText("All good")).toBeInTheDocument();
	});

	it("renders the fallback with the error text when a child throws during render", () => {
		const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {});

		render(
			<ErrorBoundary>
				<ThrowingChild />
			</ErrorBoundary>,
		);

		const fallback = screen.getByRole("alert");
		expect(fallback).toHaveTextContent("Something went wrong.");
		expect(fallback).toHaveTextContent("boom");
		expect(consoleSpy).toHaveBeenCalled();
	});
});
