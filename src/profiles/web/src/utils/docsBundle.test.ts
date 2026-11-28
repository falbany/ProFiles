import { describe, expect, it } from "vitest";
import path from "node:path";

import {
  buildDocsBundle,
  DOC_MANIFEST,
  groupLabel,
  resolveDocPath,
  resolveDocs,
  searchDocs,
  type BundledDoc,
  type RawDocFile,
} from "./docsBundle";
import { readDocsTree } from "./docsBundleNode";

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

describe("groupLabel", () => {
  it("localizes the three group labels", () => {
    expect(groupLabel("guides", "en")).toBe("Guides");
    expect(groupLabel("guides", "fr")).toBe("Guides");
    expect(groupLabel("advanced", "en")).toBe("Advanced");
    expect(groupLabel("advanced", "fr")).toBe("Avancé");
    expect(groupLabel("operations", "en")).toBe("Operations");
    expect(groupLabel("operations", "fr")).toBe("Opérations");
  });
});

describe("resolveDocs", () => {
  const realDocs = () => buildDocsBundle(readDocsTree(REAL_DOCS_ROOT)).docs;

  it("resolves the exact variant for the UI language", () => {
    const resolved = resolveDocs(realDocs(), "en");
    const hooks = resolved.find((r) => r.doc.pairId === "hooks-guide")!;
    expect(hooks.doc.lang).toBe("en");
    expect(hooks.isFallback).toBe(false);
  });

  it("falls back to the other variant labeled as fallback", () => {
    // column-library.md is French-only content with a neutral filename (call 13).
    const resolved = resolveDocs(realDocs(), "en");
    const columns = resolved.find((r) => r.doc.pairId === "column-library")!;
    expect(columns.doc.lang).toBe("fr");
    expect(columns.isFallback).toBe(true);
  });

  it("keeps language-neutral docs non-fallback in both languages", () => {
    for (const lang of ["en", "fr"] as const) {
      const resolved = resolveDocs(realDocs(), lang);
      const log = resolved.find((r) => r.doc.pairId === "log-format")!;
      expect(log.doc.lang).toBeNull();
      expect(log.isFallback).toBe(false);
    }
  });

  it("orders by group then manifest order", () => {
    const resolved = resolveDocs(realDocs(), "en");
    const pairIds = resolved.map((r) => r.doc.pairId);
    expect(pairIds.slice(0, 3)).toEqual(["docs-home", "installation-guide", "configuration-profile"]);
    // Guides block before advanced, advanced before operations.
    expect(pairIds.indexOf("docs-home")).toBeLessThan(pairIds.indexOf("advanced-guide"));
    expect(pairIds.indexOf("advanced-guide")).toBeLessThan(pairIds.indexOf("log-format"));
  });

  it("emits one entry per pairId present in the bundle", () => {
    const resolved = resolveDocs(realDocs(), "fr");
    const pairIds = resolved.map((r) => r.doc.pairId);
    expect(new Set(pairIds).size).toBe(pairIds.length);
    expect(pairIds).toHaveLength(11); // 12 manifest pairIds minus the empty stub
  });
});

describe("resolveDocPath", () => {
  it("resolves a same-directory href", () => {
    expect(resolveDocPath("hooks-guide.en.md", "./installation-guide.en.md")).toBe(
      "installation-guide.en.md",
    );
    expect(resolveDocPath("hooks-guide.en.md", "installation-guide.en.md")).toBe(
      "installation-guide.en.md",
    );
  });

  it("resolves a parent-directory href", () => {
    expect(resolveDocPath("operations/log-format.md", "../performance-metrics-guide.md")).toBe(
      "performance-metrics-guide.md",
    );
  });

  it("keeps the current path for a same-doc anchor", () => {
    expect(resolveDocPath("operations/log-format.md", "#intro")).toBe("operations/log-format.md");
  });

  it("strips query strings and anchors from relative targets", () => {
    expect(resolveDocPath("hooks-guide.en.md", "./columns-guide.en.md?x=1#top")).toBe(
      "columns-guide.en.md",
    );
  });

  it("returns absolute URLs unchanged (caller classifies them first)", () => {
    expect(resolveDocPath("hooks-guide.en.md", "https://github.com/falbany")).toBe(
      "https://github.com/falbany",
    );
  });
});

// ── searchDocs (Task 4) ──────────────────────────────────────────────────



/** A minimal BundledDoc fixture. */
function fixtureDoc(path: string, title: string, content: string, lang: "en" | "fr" | null = null): BundledDoc {
  const group = path.startsWith("operations/") ? "operations" : path.startsWith("advanced/") ? "advanced" : "guides";
  return { path, group, pairId: path.replace(/\.md$/, ""), lang, title, content };
}

describe("searchDocs", () => {
  const realDocs = () => buildDocsBundle(readDocsTree(REAL_DOCS_ROOT)).docs;

  it("ranks a title match above full-text hits", () => {
    // Synthetic titles — the real docs tree's H1s change with content edits;
    // the ORDERING (title hit before full-text hit) is the contract here.
    const docs = [
      fixtureDoc("operations/log-format.md", "Alpha", "hooks everywhere\nhooks again\nhooks third"),
      fixtureDoc("performance-metrics-guide.md", "Hooks Guide", "no term in body"),
    ];
    const hits = searchDocs(docs, "hooks");
    expect(hits[0].kind).toBe("title");
    expect(hits[0].doc.path).toBe("performance-metrics-guide.md");
  });

  it("extracts a one-line snippet containing the terms", () => {
    const hits = searchDocs(realDocs(), "if:");
    const hooks = hits.find((h) => h.doc.path === "hooks-guide.en.md" && h.kind === "fulltext")!;
    expect(hooks.snippet).toContain("if:");
    expect(hooks.snippet).not.toContain("\n");
    expect(hooks.snippet!.length).toBeLessThanOrEqual(120);
  });

  it("ranks docs with more matching lines higher", () => {
    const docs = [
      fixtureDoc("operations/log-format.md", "Alpha", "one line\nneedle here\nother"),
      fixtureDoc("performance-metrics-guide.md", "Beta", "needle\nneedle\nneedle"),
    ];
    const hits = searchDocs(docs, "needle").filter((h) => h.kind === "fulltext");
    expect(hits).toHaveLength(2);
    expect(hits[0].doc.path).toBe("performance-metrics-guide.md");
    expect(hits[0].score).toBe(3);
  });

  it("requires every term to match the line", () => {
    const docs = [fixtureDoc("operations/log-format.md", "Alpha", "hooks are great\nno conditions here")];
    const hits = searchDocs(docs, "hook if:");
    expect(hits.filter((h) => h.kind === "fulltext")).toHaveLength(0);
  });

  it("treats the query literally — regex metacharacters never throw", () => {
    expect(() => searchDocs(realDocs(), ".*?(")).not.toThrow();
    // Any hits come from literal containment only (column-library.md really
    // contains the sequence), never regex interpretation.
    for (const hit of searchDocs(realDocs(), ".*?(")) {
      expect(hit.doc.content.includes(".*?(")).toBe(true);
    }
    expect(searchDocs(realDocs(), "zzqq yyxx")).toHaveLength(0);
  });

  it("caps the snippet length", () => {
    const long = "needle " + "x".repeat(300);
    const docs = [fixtureDoc("operations/log-format.md", "Alpha", long)];
    const hits = searchDocs(docs, "needle");
    expect(hits[0].snippet!.length).toBeLessThanOrEqual(120);
  });

  it("returns nothing for an empty query", () => {
    expect(searchDocs(realDocs(), "   ")).toHaveLength(0);
  });

  it("searches both language variants", () => {
    const hits = searchDocs(realDocs(), "si debug");
    expect(hits.some((h) => h.doc.path === "hooks-guide.fr.md")).toBe(true);
  });

  it("orders title hits before full-text hits", () => {
    const docs = [
      fixtureDoc("operations/log-format.md", "Unrelated", "needle appears once"),
      fixtureDoc("performance-metrics-guide.md", "Needle", "needle again\nneedle once more"),
    ];
    const kinds = searchDocs(docs, "needle").map((h) => h.kind);
    // "Needle" is both a title hit and a full-text hit; docA is full-text only.
    expect(kinds).toEqual(["title", "fulltext", "fulltext"]);
    // Among full-text hits, more matching lines rank first (docB has two).
    const fulltext = searchDocs(docs, "needle").filter((h) => h.kind === "fulltext");
    expect(fulltext[0].doc.path).toBe("performance-metrics-guide.md");
  });
});

// ── Client-safety contract (found by the live check) ─────────────────────
// The bundle helpers run in the browser (the reading pane resolves relative
// links), so the pure module must not import Node builtins — Vite stubs
// `node:path` to undefined there and `path.posix.dirname` crashes at runtime.

import { readFileSync } from "node:fs";

describe("docsBundle client safety", () => {
  it("imports no Node builtins in the pure module", () => {
    const source = readFileSync(new URL("./docsBundle.ts", import.meta.url), "utf-8");
    expect(source).not.toMatch(/from "node:/);
  });
});

describe("resolveDocPath climb-outs (final review fix)", () => {
  it("preserves climb-outs above the docs root for the GitHub fallback", () => {
    // Live links: docs/README.md:190 and network-server-guide:410 target the
    // PROJECT README above docs/ — they must NOT clamp to docs/README.md
    // (docs-home), or the viewer navigates to the wrong document.
    expect(resolveDocPath("README.md", "../README.md")).toBe("../README.md");
    expect(resolveDocPath("network-server-guide.en.md", "../../README.md")).toBe(
      "../../README.md",
    );
  });

  it("keeps within-docs ../ links resolving normally", () => {
    expect(resolveDocPath("advanced/advanced-guide.en.md", "../README.md")).toBe("README.md");
    expect(resolveDocPath("operations/log-format.md", "../performance-metrics-guide.md")).toBe(
      "performance-metrics-guide.md",
    );
  });

  it("returns a fully-escaped path when every segment climbs out", () => {
    expect(resolveDocPath("README.md", "../..")).toBe("../..");
  });
});
