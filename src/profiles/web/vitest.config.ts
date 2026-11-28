import { defineConfig } from "vitest/config";
import { fileURLToPath } from "node:url";
import { docsBundlePlugin } from "./src/utils/docsBundleNode";

export default defineConfig({
  esbuild: {
    jsx: "automatic",
  },
  plugins: [
    // Mirror vite.config.ts so "virtual:docs-bundle" is the real repo bundle
    // under tests (issue #241).
    docsBundlePlugin({
      docsRoot: fileURLToPath(new URL("../../../docs", import.meta.url)),
    }),
  ],
  test: {
    include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
    setupFiles: ["./src/setup-tests.ts"],
    globals: true,
  },
});
