import { describe, expect, it } from "vitest";
import path from "node:path";

import {
  buildDocsBundle,
  DOC_MANIFEST,
  readDocsTree,
  type RawDocFile,
} from "./docsBundle";

/** The repo's docs/ tree, from the web cwd (`npm test` runs in src/profiles/web). */
const REAL_DOCS_ROOT = path.resolve(process.cwd(), "../../../docs");

describe("readDocsTree", () => {
  it("walks the real docs tree with POSIX paths, excluding internal dirs", () => {
    const files = readDocsTree(REAL_DOCS_ROOT);
    const paths = files.map((f) => f.path);

    // User-facing guides are all present.
    expect(paths).toContain("README.md");
    expect(paths).toContain("hooks-guide.en.md");
    expect(paths).toContain("advanced/guide-avance.fr.md");
    expect(paths).toContain("operations/log-format.md");

    // Internal trees never leak.
    expect(paths.some((p) => p.startsWith("superpowers/"))).toBe(false);
    expect(paths.some((p) => p.startsWith("design/"))).toBe(false);

    // Sorted and POSIX (no backslashes, no leading ./).
    const sorted = [...paths].sort();
    expect(paths).toEqual(sorted);
    expect(paths.every((p) => !p.includes("\\") && !p.startsWith("./"))).toBe(true);
  });
});

describe("DOC_MANIFEST", () => {
  it("maps every real docs file to exactly one allow-list row", () => {
    const files = readDocsTree(REAL_DOCS_ROOT);
    const onDisk = new Set(files.map((f) => f.path));
    const rows = DOC_MANIFEST.map((row) => row.path);

    // Every real file is mapped (the allow-list is the authority).
    for (const file of onDisk) {
      expect(rows.filter((r) => r === file).length).toBe(1);
    }
    // Every row exists on disk (no stale rows).
    for (const row of rows) {
      expect(onDisk.has(row)).toBe(true);
    }
    // PairIds resolve to unique langs — no double variant. Resolved through
    // buildDocsBundle (synthetic non-empty content, real H1s) because the
    // manifest rows intentionally omit lang (parsed from the suffix there).
    const contents = DOC_MANIFEST.map((row) => ({
      path: row.path,
      content: `# ${row.pairId} ${row.lang ?? ""}`,
    }));
    const { docs, warnings } = buildDocsBundle(contents);
    expect(warnings).toHaveLength(0);
    const variants = docs.map((doc) => `${doc.pairId}:${doc.lang ?? "*"}`);
    expect(new Set(variants).size).toBe(variants.length);
    expect(variants).toHaveLength(19);
  });

  it("bundles the real tree down to 18 docs (19 rows minus the empty stub)", () => {
    const files = readDocsTree(REAL_DOCS_ROOT);
    const { docs, warnings } = buildDocsBundle(files);
    expect(docs).toHaveLength(18);
    expect(docs.some((d) => d.pairId === "configuration-matching-guide")).toBe(false);
    expect(warnings.some((w) => w.includes("configuration-matching-guide.fr.md"))).toBe(true);
  });
});

describe("buildDocsBundle", () => {
  it("skips a 0-byte doc with a warning", () => {
    const { docs, warnings } = buildDocsBundle([
      { path: "configuration-matching-guide.fr.md", content: "" },
    ]);
    expect(docs).toHaveLength(0);
    expect(warnings).toHaveLength(1);
    expect(warnings[0]).toContain("configuration-matching-guide.fr.md");
  });

  it("derives a title when the H1 is missing", () => {
    const { docs, warnings } = buildDocsBundle([
      { path: "operations/log-format.md", content: "Some text\nmore" },
    ]);
    expect(docs).toHaveLength(1);
    expect(docs[0].title).toBe("Log format");
    expect(warnings.some((w) => w.includes("operations/log-format.md"))).toBe(true);
  });

  it("uses the first H1 verbatim when present", () => {
    const { docs } = buildDocsBundle([
      { path: "hooks-guide.en.md", content: "# Hooks Guide\n\nBody text." },
    ]);
    expect(docs[0].title).toBe("Hooks Guide");
  });

  it("parses lang from the .en/.fr suffix and honors an explicit override", () => {
    const { docs } = buildDocsBundle([
      { path: "hooks-guide.en.md", content: "# Hooks Guide" },
      { path: "hooks-guide.fr.md", content: "# Guide des Hooks" },
      { path: "column-library.md", content: "# Bibliothèque de Colonnes" },
      { path: "operations/log-format.md", content: "# Log Format" },
    ]);
    const byPath = Object.fromEntries(docs.map((d) => [d.path, d]));
    expect(byPath["hooks-guide.en.md"].lang).toBe("en");
    expect(byPath["hooks-guide.fr.md"].lang).toBe("fr");
    expect(byPath["column-library.md"].lang).toBe("fr"); // manifest override
    expect(byPath["operations/log-format.md"].lang).toBeNull();
  });

  it("assigns group and pairId from the manifest", () => {
    const { docs } = buildDocsBundle([
      { path: "advanced/guide-avance.fr.md", content: "# Guide Avancé" },
      { path: "advanced/advanced-guide.en.md", content: "# Advanced Guide" },
    ]);
    const advanced = docs.filter((d) => d.pairId === "advanced-guide");
    expect(advanced).toHaveLength(2);
    expect(advanced.every((d) => d.group === "advanced")).toBe(true);
    // Different filenames, one pairId — the pairing-table correction.
    expect(new Set(advanced.map((d) => d.path)).size).toBe(2);
  });

  it("carries the manifest label override", () => {
    const { docs } = buildDocsBundle([{ path: "README.md", content: "# ProFiles Documentation" }]);
    expect(docs[0].label).toBe("Documentation home");
  });

  it("skips a file absent from the allow-list with a warning", () => {
    const { docs, warnings } = buildDocsBundle([{ path: "notes.md", content: "# Notes" }]);
    expect(docs).toHaveLength(0);
    expect(warnings).toHaveLength(1);
    expect(warnings[0]).toContain("notes.md");
  });

  it("preserves manifest order in the bundled docs", () => {
    const { docs } = buildDocsBundle(readDocsTree(REAL_DOCS_ROOT));
    const order = DOC_MANIFEST.map((row) => row.path);
    const bundledPaths = docs.map((d) => d.path);
    expect(bundledPaths).toEqual([...order].filter((p) => bundledPaths.includes(p)));
  });
});

describe("type shapes", () => {
  it("exposes the documented interfaces", () => {
    const sample: RawDocFile = { path: "README.md", content: "# x" };
    const { docs } = buildDocsBundle([sample]);
    expect(docs[0]).toMatchObject({
      path: "README.md",
      group: "guides",
      pairId: "docs-home",
      lang: null,
      title: "x",
      label: "Documentation home",
      content: "# x",
    });
  });
});
