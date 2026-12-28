import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
	plugins: [
		react({
			babel: {
				plugins: ["babel-plugin-react-compiler"],
			},
		}),
	],
	base: "/static/react/",
	build: {
		outDir: "../backend/web/static/react",
		emptyOutDir: true,
	},
	test: {
		environment: "jsdom",
		setupFiles: ["./src/test-setup.ts"],
		css: {
			include: [/\.css/],
			modules: {
				classNameStrategy: "non-scoped",
			},
		},
	},
});
