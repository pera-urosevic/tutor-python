import { describe, expect, it } from "vitest";
import indexCss from "./index.css?raw";
import readerCss from "./components/Reader.module.css?raw";

describe("stylesheets", () => {
	it("follows the desktop color scheme in the base stylesheet", () => {
		expect(indexCss).toContain("color-scheme: light dark");
		expect(indexCss).toContain("@media (prefers-color-scheme: dark)");
	});

	it("defines the reader classes", () => {
		expect(readerCss).toContain(".reader");
		expect(readerCss).toContain(".reader .word");
	});
});
