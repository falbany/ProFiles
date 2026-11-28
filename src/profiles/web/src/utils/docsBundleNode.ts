/**
 * Node-only half of the docs bundle (issue #241): the docs/ tree reader and
 * the Vite plugin. Split from the pure `docsBundle.ts` so client code never
 * pulls Node builtins into the browser bundle — Vite stubs `node:path` to
 * undefined there, and the reading pane's link resolution crashes on first
 * render (found by the live check). Only the two build configs and the
 * plugin tests import this module.
 */

import fs from "node:fs";
import path from "node:path";
import type { Plugin } from "vite";

import { buildDocsBundle, type RawDocFile } from "./docsBundle";

/** Internal trees never shipped in the bundle (ruled decision 7). */
const EXCLUDED_DIRS = new Set(["superpowers", "design"]);

/**
 * Read the repo's `docs/` tree: every `*.md` file as `{ path, content }`
 * with POSIX relative paths, sorted for determinism. `superpowers/` and
 * `design/` never leak (ruled decision 7).
 */
export function readDocsTree(docsRoot: string): RawDocFile[] {
  const files: RawDocFile[] = [];

  const walk = (dir: string): void => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      const abs = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        if (EXCLUDED_DIRS.has(entry.name)) continue;
        walk(abs);
      } else if (entry.isFile() && entry.name.endsWith(".md")) {
        const rel = path.relative(docsRoot, abs).split(path.sep).join("/");
        files.push({ path: rel, content: fs.readFileSync(abs, "utf-8") });
      }
    }
  };
  walk(docsRoot);
  // Deterministic contract: lexicographic path order (default string sort —
  // a per-directory localeCompare walk interleaves cases like README.md).
  return files.sort((a, b) => (a.path < b.path ? -1 : a.path > b.path ? 1 : 0));
}

const VIRTUAL_DOCS_ID = "virtual:docs-bundle";
const RESOLVED_VIRTUAL_DOCS_ID = `\0${VIRTUAL_DOCS_ID}`;

/**
 * The Vite plugin behind `virtual:docs-bundle`. The `docsRoot` comes from
 * the caller (the configs compute it from `import.meta.url` — this module
 * also runs under vitest's ESM pipeline, where `__dirname` does not exist).
 *
 * `load` embeds the bundle as a JSON array literal (`export default [...]`
 * — JSON is a valid JS expression, so the default export IS the array, no
 * parse step), and warns for degenerate docs at build time. Lazy consumer
 * import keeps the bundle out of the startup chunk; vite-plugin-pwa's
 * precache then covers it, so the PWA gains offline docs for free.
 */
export function docsBundlePlugin(options: { docsRoot: string }): Plugin {
  return {
    name: "profiles-docs-bundle",
    resolveId(id) {
      if (id === VIRTUAL_DOCS_ID) return RESOLVED_VIRTUAL_DOCS_ID;
      return null;
    },
    load(id) {
      if (id !== RESOLVED_VIRTUAL_DOCS_ID) return null;
      const { docs, warnings } = buildDocsBundle(readDocsTree(options.docsRoot));
      for (const warning of warnings) {
        console.warn(warning);
      }
      return `export default ${JSON.stringify(docs)}`;
    },
  };
}
