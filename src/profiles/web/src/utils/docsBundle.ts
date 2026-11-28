/**
 * The in-app documentation bundle (issue #241) — the single source of truth
 * for which guides ship inside the web UI and how they present.
 *
 * Two consumers share this module:
 * - the Vite build (`vite.config.ts` via `docsBundlePlugin`, Task 2) reads the
 *   repo's `docs/` tree and embeds the result as a `virtual:docs-bundle`
 *   module;
 * - the UI (`api/docs.ts`, components) consumes the bundle types and the view
 *   helpers.
 *
 * Docs are read AS-IS (spec anti-goal): no content edits, no front matter.
 * All metadata comes from `DOC_MANIFEST` — an explicit allow-list, so an
 * internal or unknown doc can never leak into the bundle. Degenerate docs are
 * skipped or titled with a build-time warning, never an error.
 */

import fs from "node:fs";
import path from "node:path";
import type { Plugin } from "vite";

export type DocGroup = "guides" | "advanced" | "operations";
export type DocLang = "en" | "fr";

/** Sidebar order of the groups (ruled decision 2). */
export const DOC_GROUP_ORDER: readonly DocGroup[] = ["guides", "advanced", "operations"];

export interface BundledDoc {
  /** Path relative to `docs/`, POSIX separators (e.g. `advanced/guide-avance.fr.md`). */
  path: string;
  group: DocGroup;
  /** Language-agnostic identity — the EN/FR pairing key (ruled decision on pairing). */
  pairId: string;
  /** Variant language; `null` = language-neutral (shown in both UI languages). */
  lang: DocLang | null;
  /** First level-1 heading, or filename-derived when the doc has none. */
  title: string;
  /** Sidebar/crumb label override (falls back to `title`). */
  label?: string;
  /** Raw markdown, verbatim. */
  content: string;
}

export interface RawDocFile {
  /** Path relative to `docs/`, POSIX separators. */
  path: string;
  content: string;
}

interface ManifestRow {
  path: string;
  group: DocGroup;
  pairId: string;
  /**
   * Explicit lang override — `null` forces language-neutral, omitted ⇒
   * parsed from the `.en`/`.fr` suffix (falling back to `null`).
   */
  lang?: DocLang | null;
  label?: string;
}

/**
 * The allow-list — one row per bundled doc, in sidebar order. A doc absent
 * from this table is skipped with a build warning; adding a guide means
 * adding a row here (the completeness test in `docsBundle.test.ts` enforces
 * disk ↔ manifest agreement both ways).
 */
export const DOC_MANIFEST: readonly ManifestRow[] = [
  { path: "README.md", group: "guides", pairId: "docs-home", lang: null, label: "Documentation home" },
  { path: "installation-guide.en.md", group: "guides", pairId: "installation-guide" },
  { path: "installation-guide.fr.md", group: "guides", pairId: "installation-guide" },
  { path: "configuration-profile.en.md", group: "guides", pairId: "configuration-profile" },
  { path: "configuration-profile.fr.md", group: "guides", pairId: "configuration-profile" },
  { path: "configuration-matching-guide.fr.md", group: "guides", pairId: "configuration-matching-guide", lang: "fr" },
  { path: "hooks-guide.en.md", group: "guides", pairId: "hooks-guide" },
  { path: "hooks-guide.fr.md", group: "guides", pairId: "hooks-guide" },
  { path: "columns-guide.en.md", group: "guides", pairId: "columns-guide" },
  { path: "columns-guide.fr.md", group: "guides", pairId: "columns-guide" },
  { path: "barcode-scanner.en.md", group: "guides", pairId: "barcode-scanner" },
  { path: "barcode-scanner.fr.md", group: "guides", pairId: "barcode-scanner" },
  { path: "network-server-guide.en.md", group: "guides", pairId: "network-server-guide" },
  { path: "network-server-guide.fr.md", group: "guides", pairId: "network-server-guide" },
  { path: "advanced/advanced-guide.en.md", group: "advanced", pairId: "advanced-guide" },
  { path: "advanced/guide-avance.fr.md", group: "advanced", pairId: "advanced-guide" },
  { path: "operations/log-format.md", group: "operations", pairId: "log-format", lang: null },
  { path: "performance-metrics-guide.md", group: "operations", pairId: "performance-metrics-guide", lang: null },
  { path: "column-library.md", group: "operations", pairId: "column-library", lang: "fr" },
];

/** Internal trees never shipped in the bundle (ruled decision 7). */
const EXCLUDED_DIRS = new Set(["superpowers", "design"]);

const WARNING_PREFIX = "docs bundle: ";

/** Parse the `.en`/`.fr` filename suffix; `null` for language-neutral names. */
function parseLangSuffix(docPath: string): DocLang | null {
  const match = /\.(en|fr)\.md$/.exec(docPath);
  return match ? (match[1] as DocLang) : null;
}

/**
 * Filename-derived title fallback ("operations/log-format.md" → "Log
 * format"): strip the extension, split on separators, capitalize the first
 * word. Warned at build time so real titles eventually replace it.
 */
function deriveTitle(docPath: string): string {
  const base = path.posix.basename(docPath).replace(/\.md$/, "").replace(/[-_]+/g, " ").trim();
  if (!base) return docPath;
  return base.charAt(0).toUpperCase() + base.slice(1);
}

/** The first level-1 heading's text, or `null` when the doc has none. */
function extractH1(content: string): string | null {
  const match = /^#\s+(.+)$/m.exec(content);
  return match ? match[1].trim() : null;
}

/**
 * Build the bundle from raw doc files. Only allow-listed paths ship; a
 * 0-byte doc is skipped with a warning (a blank pane helps no one); a doc
 * without a level-1 heading is bundled with a filename-derived title. Docs
 * come out in manifest order regardless of input order.
 */
export function buildDocsBundle(files: RawDocFile[]): { docs: BundledDoc[]; warnings: string[] } {
  const warnings: string[] = [];
  const byPath = new Map(files.map((file) => [file.path, file.content]));

  for (const file of files) {
    if (!DOC_MANIFEST.some((row) => row.path === file.path)) {
      warnings.push(`${WARNING_PREFIX}${file.path} is not in the allow-list — skipping`);
    }
  }

  const docs: BundledDoc[] = [];
  for (const row of DOC_MANIFEST) {
    const content = byPath.get(row.path);
    if (content === undefined) continue; // not on disk in this input set
    if (content.length === 0) {
      warnings.push(`${WARNING_PREFIX}${row.path} is empty — skipping`);
      continue;
    }
    const h1 = extractH1(content);
    if (!h1) {
      warnings.push(`${WARNING_PREFIX}${row.path} has no level-1 heading — title derived from the filename`);
    }
    docs.push({
      path: row.path,
      group: row.group,
      pairId: row.pairId,
      lang: row.lang !== undefined ? row.lang : parseLangSuffix(row.path),
      title: h1 ?? deriveTitle(row.path),
      ...(row.label ? { label: row.label } : {}),
      content,
    });
  }
  return { docs, warnings };
}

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
 * The Vite plugin behind `virtual:docs-bundle` (pattern precedent: this
 * config already reads the repo-root pyproject.toml at build time). The
 * `docsRoot` comes from the caller — this module also runs under vitest's
 * ESM pipeline, where `__dirname` does not exist.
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

// ── View helpers (consumed by the DocsViewerModal, Tasks 5–7 of the plan) ──

/** Display names of the groups per UI language (ruled decision 2). */
const DOC_GROUP_LABELS: Record<DocGroup, { en: string; fr: string }> = {
  guides: { en: "Guides", fr: "Guides" },
  advanced: { en: "Advanced", fr: "Avancé" },
  operations: { en: "Operations", fr: "Opérations" },
};

/** The localized display name of a sidebar group. */
export function groupLabel(group: DocGroup, lang: "en" | "fr"): string {
  return DOC_GROUP_LABELS[group][lang];
}

/** One sidebar entry: the resolved variant plus whether it fell back. */
export interface ResolvedDoc {
  doc: BundledDoc;
  /** True when the UI language's variant is missing and the other one shows (labeled). */
  isFallback: boolean;
}

/**
 * Resolve the per-pairId document list for a UI language: exact-lang variant
 * first, else the pairId's other variant with `isFallback: true` (the "(FR)"
 * tag — shown, never hidden); language-neutral docs are never fallbacks.
 * Ordering follows DOC_GROUP_ORDER then manifest order, over the pairIds
 * actually present in *docs*.
 */
export function resolveDocs(docs: BundledDoc[], lang: "en" | "fr"): ResolvedDoc[] {
  const byPairId = new Map<string, BundledDoc[]>();
  for (const doc of docs) {
    const members = byPairId.get(doc.pairId) ?? [];
    members.push(doc);
    byPairId.set(doc.pairId, members);
  }

  const resolved: ResolvedDoc[] = [];
  const seen = new Set<string>();
  for (const group of DOC_GROUP_ORDER) {
    for (const row of DOC_MANIFEST) {
      if (row.group !== group) continue;
      if (seen.has(row.pairId)) continue; // one entry per pairId — the first row fixes its position
      const members = byPairId.get(row.pairId);
      if (!members) continue;
      const exact = members.find((doc) => doc.lang === lang);
      if (exact) {
        resolved.push({ doc: exact, isFallback: false });
        seen.add(row.pairId);
        continue;
      }
      const other = members.find((doc) => doc.lang !== null && doc.lang !== lang);
      if (other) {
        resolved.push({ doc: other, isFallback: true });
        seen.add(row.pairId);
        continue;
      }
      // Language-neutral (or nothing left — cannot happen for a mapped pair).
      const neutral = members[0];
      if (neutral) {
        resolved.push({ doc: neutral, isFallback: false });
        seen.add(row.pairId);
      }
    }
  }
  return resolved;
}

/**
 * Resolve a relative link target against *currentPath* (POSIX, relative to
 * docs/): join, normalize, strip query/hash. Absolute URLs pass through
 * unchanged — the caller classifies those before reaching here.
 */
export function resolveDocPath(currentPath: string, href: string): string {
  if (/^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith("//")) {
    return href;
  }
  const withoutSuffix = href.split("#")[0].split("?")[0];
  if (!withoutSuffix) return currentPath; // pure "#anchor" link
  const currentDir = path.posix.dirname(currentPath);
  const joined = path.posix.normalize(path.posix.join(currentDir, withoutSuffix));
  return joined.replace(/^\.\//, "");
}

// ── Search (ruled decision 3: title matches first, then full-text) ──

import { fuzzyScore } from "./commands";

export interface DocHit {
  doc: BundledDoc;
  kind: "title" | "fulltext";
  /** First matching line, whitespace-collapsed and capped (full-text hits only). */
  snippet: string | null;
  /** Ranking score: fuzzyScore result for titles, matching-line count for full-text. */
  score: number;
}

const SNIPPET_MAX = 120;

/** Collapse a raw markdown line to a single spaced one-liner, capped. */
function toSnippet(rawLine: string): string {
  const line = rawLine.replace(/\s+/g, " ").trim();
  if (line.length <= SNIPPET_MAX) return line;
  return `${line.slice(0, SNIPPET_MAX - 1)}…`;
}

/**
 * Search the bundle for *query*. Title hits first (the palette's own
 * fuzzy ranking over the doc's title and label), then full-text hits: a
 * line matches when every whitespace-separated term occurs as a
 * case-insensitive SUBSTRING — user input is matched literally, never as a
 * regexp. Both language variants are searched (call 5): the FR-only and
 * language-neutral content stays reachable from either UI language.
 */
export function searchDocs(docs: BundledDoc[], query: string): DocHit[] {
  const trimmed = query.trim();
  if (!trimmed) return [];
  const terms = trimmed.toLowerCase().split(/\s+/).filter(Boolean);
  const orderOf = (doc: BundledDoc): number => {
    const index = DOC_MANIFEST.findIndex((row) => row.path === doc.path);
    return index === -1 ? DOC_MANIFEST.length : index;
  };

  const titleHits: DocHit[] = [];
  const fullHits: DocHit[] = [];

  for (const doc of docs) {
    const titleScore = Math.max(
      fuzzyScore(doc.label ?? "", trimmed) ?? Number.NEGATIVE_INFINITY,
      fuzzyScore(doc.title, trimmed) ?? Number.NEGATIVE_INFINITY,
    );
    if (titleScore > Number.NEGATIVE_INFINITY) {
      titleHits.push({ doc, kind: "title", snippet: null, score: titleScore });
    }

    let matchCount = 0;
    let snippet: string | null = null;
    for (const rawLine of doc.content.split("\n")) {
      const line = rawLine.toLowerCase();
      if (terms.every((term) => line.includes(term))) {
        matchCount += 1;
        if (!snippet) snippet = toSnippet(rawLine);
      }
    }
    if (matchCount > 0) {
      fullHits.push({ doc, kind: "fulltext", snippet, score: matchCount });
    }
  }

  const byRank = (a: DocHit, b: DocHit): number =>
    b.score - a.score || orderOf(a.doc) - orderOf(b.doc);
  titleHits.sort(byRank);
  fullHits.sort(byRank);
  return [...titleHits, ...fullHits];
}
