import { afterEach, describe, expect, it, vi } from "vitest";
import path from "node:path";

import { docsBundlePlugin } from "../utils/docsBundleNode";
import type { RawDocFile } from "../utils/docsBundle";
import { loadDocs } from "./docs";

/** The repo's docs/ tree, from the web cwd (`npm test` runs in src/profiles/web). */
const REAL_DOCS_ROOT = path.resolve(process.cwd(), "../../../docs");

afterEach(() => {
  vi.restoreAllMocks();
});

describe("loadDocs", () => {
  it("resolves the real bundled docs", async () => {
    // `vitest.config.ts` wires docsBundlePlugin, so "virtual:docs-bundle"
    // is the real bundle built from the repo tree.
    const docs = await loadDocs();
    expect(docs).toHaveLength(18);
    expect(docs.some((d) => d.pairId === "docs-home")).toBe(true);
  });

  it("memoizes the import", async () => {
    const first = await loadDocs();
    const second = await loadDocs();
    expect(second).toBe(first);
  });
});

/** Unwrap a Vite ObjectHook into a plain 1-arg callable for tests (the
 * plugin's hooks don't use `this`). */
function hookOf(
  plugin: ReturnType<typeof docsBundlePlugin>,
  name: "resolveId" | "load",
): (id: string) => string | undefined | null {
  const hook = plugin[name];
  const fn = typeof hook === "function" ? hook : hook?.handler;
  return fn as unknown as (id: string) => string | undefined | null;
}

describe("docsBundlePlugin", () => {
  it("resolves the virtual module id", () => {
    const plugin = docsBundlePlugin({ docsRoot: REAL_DOCS_ROOT });
    const resolved = hookOf(plugin, "resolveId")("virtual:docs-bundle");
    expect(resolved).toContain("virtual:docs-bundle");
  });

  it("load emits the JSON bundle and warns for degenerate docs", () => {
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    const plugin = docsBundlePlugin({ docsRoot: REAL_DOCS_ROOT });
    const id = hookOf(plugin, "resolveId")("virtual:docs-bundle")!;
    const source = hookOf(plugin, "load")(id) as string;

    expect(source.startsWith("export default ")).toBe(true);
    const docs = JSON.parse(source.slice("export default ".length)) as Array<{
      path: string;
      pairId: string;
      content: string;
    }>;
    expect(docs).toHaveLength(18);
    expect(docs.every((d) => typeof d.content === "string" && d.content.length > 0)).toBe(true);
    // The 0-byte stub warns at build time instead of shipping a blank pane.
    expect(warnSpy).toHaveBeenCalledWith(expect.stringContaining("configuration-matching-guide.fr.md"));
  });

  it("load inlines every file's raw markdown verbatim", () => {
    const plugin = docsBundlePlugin({ docsRoot: REAL_DOCS_ROOT });
    const source = hookOf(plugin, "load")(hookOf(plugin, "resolveId")("virtual:docs-bundle")!) as string;
    const docs = JSON.parse(source.slice("export default ".length)) as Array<RawDocFile & { title: string }>;
    const hooks = docs.find((d) => d.path === "hooks-guide.en.md")!;
    expect(hooks.content).toContain("if:");
    expect(hooks.title.length).toBeGreaterThan(0);
  });
});
