# In-App Documentation Viewer (Issue #241) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every guide under `docs/` readable inside the web UI — a DocsViewerModal (header search, grouped EN/FR sidebar, markdown pane) opened from a StatusBar button, a palette command and Ctrl+Shift+D, with the docs bundled at build time (no Python, no packaging change).

**Architecture:** A pure module (`src/utils/docsBundle.ts`) owns the manifest allow-list, the bundle builder (with degenerate-doc rules) and a Vite-plugin factory; `vite.config.ts` wires the factory into a `virtual:docs-bundle` module (lazy dynamic import → own chunk, PWA-precached). A small client (`src/api/docs.ts`) memoizes the import. View helpers (variant resolution, grouping, search) are pure and unit-tested; `DocsMarkdown.tsx` reuses `MarkdownMessage`'s themed mapping minus `remark-breaks`; `DocsViewerModal.tsx` follows the LogViewerModal shell idiom with a distinct darker rail (ruled decision 6).

**Tech Stack:** React 19 + TypeScript + Tailwind v4 tokens, react-markdown + remark-gfm (existing deps — **zero new runtime dependencies**), Vite 6 virtual modules, vitest + testing-library.

**Spec:** `docs/superpowers/specs/2026-11-28-docs-viewer-design.md` (approved 2026-11-28; mockup reference `.zcode/mockups/docs-viewer-mockup.html`).

## Global Constraints

- **Branch:** work on `feat/241-docs-viewer` (create from `main` in Task 1 Step 0).
- **Zero new runtime dependencies** (spec anti-goal). No Python/server/packaging changes at all.
- Docs are read **as-is**: no content edits, no front matter added, no MDX retrofit.
- `docs/superpowers/**` and `docs/design/**` are always excluded from the bundle.
- Commit messages follow repo style: `feat(web): … (#241)` / `test(web): … (#241)`.
- Web tests run from `src/profiles/web` with `npm test -- <file>` (vitest include: `src/**/*.{test.ts,test.tsx}`); every new module's tests are colocated next to it.
- Quality gates before the final commit (Task 8): `ruff format --check .`, `ruff check .`, `pylint src/profiles`, `pyright src/profiles`, `pytest`, `npm test` (web), `npm run build` (web), rebuilt `web/dist` committed.
- New user-visible strings are hardcoded English like their neighbors (no i18n layer), except sidebar group labels which follow the `language` prop via the EN/FR map from Task 3.

## Review Focus

Failure modes the spec implies but no single task's happy path exercises — each is pinned by the named test:

1. **A new 0-byte or heading-less doc lands in `docs/` later** — must skip (0-byte) or bundle with a derived title (no H1), always as a build warning, never breaking `npm run build`. Pinned: Task 1, `skips a 0-byte doc with a warning` / `derives a title when the H1 is missing`.
2. **A new unmapped doc is dropped into `docs/`** — must not silently ship: skipped with a warning until its manifest row exists. Pinned: Task 1, `skips a file absent from the allow-list with a warning`.
3. **Wrapped prose in the reading pane** — a future edit that re-adds `remark-breaks` would hard-break every wrapped line; the test asserts a two-line paragraph renders one `<p>` with no `<br>`. Pinned: Task 5, `does not hard-break wrapped prose`.
4. **Hostile search input** — regex metacharacters (`.*?(`) and 300-char queries are matched literally and never throw; snippets never exceed the 120-char cap. Pinned: Task 4, `treats the query literally` / `caps the snippet length`.
5. **Modal keyboard contract** — Escape closes the docs modal; with it open, global shortcuts are inert (typing in the search input must not trigger Ctrl+R / `?` etc.). Pinned: Task 6 Escape test, Task 7 `anyModalOpen` test.

---

### Task 1: Docs bundle core — types, manifest, builder, tree reader

**Files:**
- Create: `src/profiles/web/src/utils/docsBundle.ts`
- Test: `src/profiles/web/src/utils/docsBundle.test.ts`

**Interfaces:**
- Consumes: nothing (standalone pure module + node `fs` for the tree reader).
- Produces (used by every later task):
  - `type DocGroup = "guides" | "advanced" | "operations"`
  - `type DocLang = "en" | "fr"`
  - `interface BundledDoc { path: string; group: DocGroup; pairId: string; lang: DocLang | null; title: string; label?: string; content: string }`
  - `interface RawDocFile { path: string; content: string }` (path POSIX, relative to `docs/`)
  - `buildDocsBundle(files: RawDocFile[]): { docs: BundledDoc[]; warnings: string[] }`
  - `readDocsTree(docsRoot: string): RawDocFile[]` (recursive `.md` walk, excludes `docs/superpowers/**` and `docs/design/**`, paths POSIX)

- [ ] **Step 0: Create the branch**

```bash
git checkout main && git pull && git checkout -b feat/241-docs-viewer
```

- [ ] **Step 1: Write the failing tests** in `docsBundle.test.ts`

Cover, at minimum (names are the contract):
- `maps every real docs file to exactly one allow-list row` — integration against the real tree: `const files = readDocsTree(path.resolve(process.cwd(), "../../../docs"))` (cwd = `src/profiles/web` when run via `npm test`; if vitest is ever invoked elsewhere, derive the same repo-`docs` path another way — the assertion, not the mechanism, is the contract). Assert: every file path appears in `DOC_MANIFEST` exactly once, `superpowers/` and `design/` files appear in neither, and `buildDocsBundle(files).docs` has length 18 (19 mapped rows minus the 0-byte stub).
- `skips a 0-byte doc with a warning` — fixture `[{ path: "configuration-matching-guide.fr.md", content: "" }]` → not in `docs`, one warning containing the path.
- `derives a title when the H1 is missing` — fixture content `"Some text\nmore"` at path `operations/log-format.md` → title `"Log format"` (filename-derived: strip `.md`, split on `-`/`_`, capitalize words), plus a warning; H1 present → title is the H1 text verbatim.
- `parses lang from the .en/.fr suffix and honors an explicit override` — `hooks-guide.fr.md` → `lang: "fr"`; `column-library.md` → `lang: "fr"` (manifest override); `operations/log-format.md` → `lang: null`.
- `assigns group and pairId from the manifest` — `advanced/guide-avance.fr.md` → `{ group: "advanced", pairId: "advanced-guide" }` (same pairId as `advanced-guide.en.md`, different filename).
- `skips a file absent from the allow-list with a warning` — fixture path `notes.md` → not in `docs`, one warning.

- [ ] **Step 2: Run to verify they fail**

Run: `npm test -- src/utils/docsBundle.test.ts`
Expected: FAIL (module not found).

- [ ] **Step 3: Implement `docsBundle.ts`**

- `DOC_MANIFEST: readonly ManifestRow[]` — ordered array (this order is the sidebar order), one row per bundled path. Exact rows (the spec pins these):

```ts
// { path, group, pairId, lang? } — lang omitted ⇒ parsed from the .en/.fr suffix (null if none)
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
```

- `buildDocsBundle`: keep only files matching a manifest row (unmapped → warning, skip); 0-byte → warning, skip; title = first `^# ` line text (trim), else filename-derived + warning; `lang` = row override ?? suffix parse ?? null; `label` carried from the row.
- `readDocsTree`: `fs.readdirSync` recursion over `docsRoot`, skipping `superpowers`/`design` dirs, returning `{ path, content }` with POSIX relative paths (sorted for determinism).
- Warnings are plain strings prefixed `docs bundle: `.

- [ ] **Step 4: Run to verify they pass**

Run: `npm test -- src/utils/docsBundle.test.ts`
Expected: PASS. If the real-tree integration count differs from 18, a manifest row is wrong — fix the row, not the test.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/utils/docsBundle.ts src/profiles/web/src/utils/docsBundle.test.ts
git commit -m "feat(web): docs bundle core — manifest, builder, degenerate-doc rules (#241)"
```

---

### Task 2: Vite plugin, virtual module, ambient type, docs client

**Files:**
- Modify: `src/profiles/web/src/utils/docsBundle.ts` (append the plugin factory)
- Modify: `src/profiles/web/vite.config.ts`, `src/profiles/web/vitest.config.ts`, `src/profiles/web/src/vite-env.d.ts`
- Create: `src/profiles/web/src/api/docs.ts`
- Test: `src/profiles/web/src/api/docs.test.ts`

**Interfaces:**
- Consumes: `buildDocsBundle`, `readDocsTree`, `RawDocFile` (Task 1).
- Produces:
  - `docsBundlePlugin(options: { docsRoot: string }): Plugin` — Vite plugin; resolves id `"virtual:docs-bundle"` (resolved id `"\0virtual:docs-bundle"`), `load` returns `export default <JSON array of BundledDoc>` and `console.warn`s each bundle warning.
  - `loadDocs(): Promise<BundledDoc[]>` — dynamic `import("virtual:docs-bundle")`, JSON-parse, memoized (module-level promise cache; concurrent and repeat calls share one import).
  - Ambient declaration in `vite-env.d.ts`: `declare module "virtual:docs-bundle" { const docs: import("../utils/docsBundle").BundledDoc[]; export default docs; }` (adjust the relative path to the actual d.ts location — `vite-env.d.ts` sits in `src/`, so `./utils/docsBundle`).

- [ ] **Step 1: Write the failing tests** in `src/api/docs.test.ts`

- `resolves the real bundled docs` — the plugin is wired into `vitest.config.ts` (Step 3), so the virtual module is real here: `const docs = await loadDocs(); expect(docs.length).toBe(18); expect(docs.some(d => d.pairId === "docs-home")).toBe(true);`
- `memoizes the import` — call twice, assert the same array identity (`toBe`), and that `import("virtual:docs-bundle")` ran once (spy via `vi.mock("virtual:docs-bundle", ...)` returning a sentinel is an acceptable alternative if identity proves flaky — mock the specifier, assert one factory call).
- `docsBundlePlugin.load emits the JSON bundle and warnings` — unit: `const plugin = docsBundlePlugin({ docsRoot: <real docs path> }); const id = plugin.resolveId!("virtual:docs-bundle")`; assert it resolves (string containing `virtual:docs-bundle`), `load(id)` returns a string starting `export default ` whose parsed JSON is the 18-doc bundle, and a warning was `console.warn`ed for the empty stub (spy on `console.warn`).

- [ ] **Step 2: Run to verify they fail**

Run: `npm test -- src/api/docs.test.ts`
Expected: FAIL (`./api/docs` and the plugin factory don't exist).

- [ ] **Step 3: Implement**

- `docsBundlePlugin` in `docsBundle.ts` (the module already imports `node:fs`/`node:path` for the reader — keep it path-agnostic: `docsRoot` comes from the caller). Type the return as Vite's `Plugin` — import type from `"vite"` (dev dep, type-only, not a runtime dep).
- `src/api/docs.ts`: memoized `loadDocs()` per the interface above.
- `vite-env.d.ts`: the ambient module declaration.
- `vite.config.ts`: `import { docsBundlePlugin } from "./src/utils/docsBundle";` add `docsBundlePlugin({ docsRoot: fileURLToPath(new URL("../../../docs", import.meta.url)) })` to `plugins` (drop `fileURLToPath`/`URL` imports in — the config already imports `fs`/`path` from node). Use the same `import.meta.url` idiom in `vitest.config.ts` (do NOT use `__dirname` in `docsBundle.ts` itself — it runs ESM under vitest).
- PWA precache note: nothing to do — `vite-plugin-pwa` precaches `dist` output including the lazy chunk.

- [ ] **Step 4: Run to verify they pass**

Run: `npm test -- src/api/docs.test.ts && npm test -- src/utils/docsBundle.test.ts`
Expected: PASS. Also `npm run build` once here to prove `tsc -b` accepts the ambient module and Vite emits the chunk — expect a successful build with a new lazy chunk for the bundle.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/utils/docsBundle.ts src/profiles/web/src/api/docs.ts src/profiles/web/src/api/docs.test.ts src/profiles/web/src/vite-env.d.ts src/profiles/web/vite.config.ts src/profiles/web/vitest.config.ts
git commit -m "feat(web): virtual:docs-bundle module via Vite plugin + memoized docs client (#241)"
```

---

### Task 3: View helpers — variant resolution, grouping, link resolution

**Files:**
- Modify: `src/profiles/web/src/utils/docsBundle.ts` (append)
- Test: `src/profiles/web/src/utils/docsBundle.test.ts` (append)

**Interfaces:**
- Consumes: `BundledDoc`, `DocGroup`, `DocLang` (Task 1).
- Produces (used by Tasks 6–7):
  - `DOC_GROUP_ORDER: readonly DocGroup[]` (`["guides", "advanced", "operations"]`)
  - `groupLabel(group: DocGroup, lang: "en" | "fr"): string` — `"Guides"/"Guides"`, `"Advanced"/"Avancé"`, `"Operations"/"Opérations"`
  - `interface ResolvedDoc { doc: BundledDoc; isFallback: boolean }`
  - `resolveDocs(docs: BundledDoc[], lang: "en" | "fr"): ResolvedDoc[]` — one entry per pairId in `DOC_GROUP_ORDER` × manifest order; exact-lang match first, else the pairId's other variant with `isFallback: true`; lang-null docs always included with `isFallback: false`.
  - `resolveDocPath(currentPath: string, href: string): string` — POSIX join + normalize of a relative href against the current doc's dir (strips `?query`/`#hash`); `./x.md`, `../advanced/y.md`, `#section` (→ currentPath) all handled.

- [ ] **Step 1: Write the failing tests** (append)

- `resolves the exact variant for the UI language` — EN docs + lang "en" → `isFallback: false` for hooks EN.
- `falls back to the other variant labeled as fallback` — bundle with only `hooks-guide.fr.md` + lang "en" → hooks entry is the FR doc, `isFallback: true`. (The real bundle's `column-library.md` gives the same assertion under lang "en".)
- `keeps language-neutral docs non-fallback in both languages` — `log-format.md` under "en" and "fr".
- `orders by group then manifest order` — assert the first three pairIds for lang "en" are `docs-home, installation-guide, configuration-profile`.
- `groupLabel` — EN/FR pairs for the three groups.
- `resolveDocPath` — `"hooks-guide.en.md"` + `"./installation-guide.en.md"` → `"installation-guide.en.md"`; `"operations/log-format.md"` + `"../performance-metrics-guide.md"` → `"performance-metrics-guide.md"`; + `"#intro"` → `"operations/log-format.md"`; + `"https://github.com/…"` → unchanged (caller classifies absolute URLs first — this function is only called for relative hrefs).

- [ ] **Step 2: Run to verify they fail**

Run: `npm test -- src/utils/docsBundle.test.ts`
Expected: new tests FAIL (helpers missing).

- [ ] **Step 3: Implement** the four helpers (straightforward over the manifest order — `DOC_MANIFEST` order defines within-group order; filter by which pairIds exist in `docs`).

- [ ] **Step 4: Run to verify they pass**

Run: `npm test -- src/utils/docsBundle.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/utils/docsBundle.ts src/profiles/web/src/utils/docsBundle.test.ts
git commit -m "feat(web): docs view helpers — variant fallback, grouping, relative-path resolution (#241)"
```

---

### Task 4: Search — title-first ranking with full-text snippets

**Files:**
- Modify: `src/profiles/web/src/utils/docsBundle.ts` (append)
- Test: `src/profiles/web/src/utils/docsBundle.test.ts` (append)

**Interfaces:**
- Consumes: `BundledDoc`; `fuzzyScore` from `./commands` (import — **no re-implementation**, ruling 3 of the spec).
- Produces (consumed by Task 6):
  - `interface DocHit { doc: BundledDoc; kind: "title" | "fulltext"; snippet: string | null; score: number }` — `score` is the ranking score: `fuzzyScore` result for title hits, matching-line count for full-text hits (the component only renders; ordering is `searchDocs`'s job).
  - `searchDocs(docs: BundledDoc[], query: string): DocHit[]` — empty/whitespace query → `[]`. Title hits: `fuzzyScore(doc.title, query) !== null` (also try `doc.label`). Full-text: a line "matches" when **every** whitespace-separated query term occurs as a case-insensitive substring of the line; per doc take the first matching line, whitespace-collapsed, capped at 120 chars (`snippet`). Order: title hits (score desc, then manifest order) before full-text hits (score desc, then title score desc, then manifest order). Both language variants are searched (call 5).

- [ ] **Step 1: Write the failing tests** (append)

- `ranks a title match above full-text hits` — query "hooks" against the real bundle: the hooks EN doc is first and `kind: "title"`.
- `extracts a one-line snippet containing the terms` — query `"if:"` against the real bundle: the hooks EN doc has a full-text hit whose snippet contains `if:`; assert the snippet is a single line (no `\n`) and ≤ 120 chars.
- `ranks docs with more matching lines higher` — fixture two docs, the second containing the term on 3 lines vs 1 → full-text order.
- `requires every term to match the line` — query `"hook if:"` against a fixture line containing only `hook` → no hit for that line.
- `treats the query literally` — query `".*?("` against any bundle → returns without throwing (empty or whatever literal matches; the contract is "no throw, no regex interpretation").
- `caps the snippet length` — fixture with a 300-char matching line → snippet ≤ 120 chars.
- `returns nothing for an empty query` — `searchDocs(docs, "  ")` → `[]`.
- `searches both language variants` — query `"si DEBUG"` hits `hooks-guide.fr.md` (its `if: "env:DEBUG"` line region) under the EN bundle.

- [ ] **Step 2: Run to verify they fail**

Run: `npm test -- src/utils/docsBundle.test.ts`
Expected: new tests FAIL.

- [ ] **Step 3: Implement `searchDocs`** (pure; `String.prototype.includes` for line terms — no RegExp from user input; title score via `fuzzyScore`).

- [ ] **Step 4: Run to verify they pass**

Run: `npm test -- src/utils/docsBundle.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/utils/docsBundle.ts src/profiles/web/src/utils/docsBundle.test.ts
git commit -m "feat(web): docs search — palette-grade title ranking + full-text snippets (#241)"
```

---

### Task 5: DocsMarkdown — the reading-pane renderer

**Files:**
- Modify: `src/profiles/web/src/components/MarkdownMessage.tsx` — export the existing `markdownComponents` mapping (`export const markdownComponents: Components = {...}`; nothing else changes).
- Create: `src/profiles/web/src/components/DocsMarkdown.tsx`
- Test: `src/profiles/web/src/components/DocsMarkdown.test.tsx`

**Interfaces:**
- Consumes: `markdownComponents` (MarkdownMessage), `react-markdown`, `remark-gfm`; `resolveDocPath` (Task 3).
- Produces (consumed by Task 6):
  - `interface DocsMarkdownProps { text: string; currentPath: string; onNavigate: (path: string, anchor: string | null) => void }`
  - Link classification inside the component (spec "Links" ruling): `http(s)://` → `<a target="_blank" rel="noopener noreferrer">`; href starting `#` → inert (rendered as a non-interactive span styled like a link); relative → resolve via `resolveDocPath(currentPath, href)` and call `onNavigate(resolved, anchor|null)` on click (rendered as a button-styled-as-link or `<a role="button">` — must be keyboard-activatable; the test clicks it). **Not** rendered through `unescapeMessageText` and **not** passed `remark-breaks` — only `remarkGfm`.

- [ ] **Step 1: Write the failing tests** in `DocsMarkdown.test.tsx`

- `renders GFM tables and headings` — fixture with a heading + table → `h*` element and `<table>` present.
- `does not hard-break wrapped prose` — text `"first line\nsecond line"` → exactly one `<p>` containing both lines and **no `<br>`** (Review Focus #3).
- `opens external links in a new tab` — `[x](https://example.com)` → `<a target="_blank" rel="noopener noreferrer">`.
- `navigates in-viewer for bundled relative links` — `[x](./other.md)` with `currentPath: "hooks-guide.en.md"` → clicking calls `onNavigate("other.md", null)`.
- `passes the anchor for same-doc section links` — `[x](./other.md#setup)` → `onNavigate("other.md", "setup")`.
- `renders anchors inert` — `[x](#intro)` → element exists but clicking does not call `onNavigate`.
- `falls back to a GitHub blob URL for unbundled relative targets` — `[x](../pyproject.toml)` → `<a>` whose href is `https://github.com/falbany/ProFiles/blob/main/pyproject.toml` (call 6).

- [ ] **Step 2: Run to verify they fail**

Run: `npm test -- src/components/DocsMarkdown.test.tsx`
Expected: FAIL (component missing).

- [ ] **Step 3: Implement `DocsMarkdown`** — `ReactMarkdown` + `remarkGfm`, spread `markdownComponents` and override `a` per the classification. Export only the component.

- [ ] **Step 4: Run to verify they pass**

Run: `npm test -- src/components/DocsMarkdown.test.tsx`
Expected: PASS. (`npm test -- src/components/MarkdownMessage.test.tsx` if that file exists — must still pass unchanged after the export.)

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/components/DocsMarkdown.tsx src/profiles/web/src/components/DocsMarkdown.test.tsx src/profiles/web/src/components/MarkdownMessage.tsx
git commit -m "feat(web): DocsMarkdown reading pane — GFM theming, in-viewer links, no remark-breaks (#241)"
```

---

### Task 6: Rail tokens + DocsViewerModal

**Files:**
- Modify: `src/profiles/web/src/index.css` — add three semantic rail tokens to the dark and light token blocks and map them in `@theme inline`:
  - dark: `--app-rail: rgb(2 6 23 / 0.38); --app-rail-hover: var(--app-hover); --app-rail-active: var(--app-elevated);`
  - light: `--app-rail: rgb(226 232 240 / 0.6); --app-rail-hover: rgb(255 255 255 / 0.65); --app-rail-active: #ffffff;`
  - `@theme inline`: `--color-rail: var(--app-rail); --color-rail-hover: var(--app-rail-hover); --color-rail-active: var(--app-rail-active);`
- Create: `src/profiles/web/src/components/DocsViewerModal.tsx`
- Test: `src/profiles/web/src/components/DocsViewerModal.test.tsx`

**Interfaces:**
- Consumes: `loadDocs` (`../api/docs` — tests `vi.mock` it, the established idiom), `resolveDocs`, `DOC_GROUP_ORDER`, `groupLabel`, `searchDocs`, `DocHit` (Tasks 1–4), `DocsMarkdown` (Task 5), `useModalA11y` (`isOpen, onClose, dialogRef, initialFocusRef` — returns the dialog `onKeyDown`).
- Produces (consumed by Task 7):
  - `interface DocsViewerModalProps { isOpen: boolean; language: "en" | "fr"; onClose: () => void }`
  - Behavior contract: `isOpen === false` → render `null` (LogViewerModal idiom). On open, `loadDocs()` once (module-level memo makes repeat opens cheap); while loading show a "Loading documentation…" placeholder; on error show a plain error line with a Retry button. Initial document: the `docs-home` pairId. Header: BookOpen icon chip + "Documentation" + crumb (`› <current label>`) + search input (`aria-label="Search documentation"`, placeholder "Search documentation…") + `<kbd>Ctrl+Shift+D</kbd>` + close X. Sidebar: `bg-rail` distinct darker rail (ruled decision 6); empty query → groups via `DOC_GROUP_ORDER`/`groupLabel(language)` with resolved entries (`label ?? title`, `(FR)`/`(EN)` fallback tag styled amber for `isFallback`, neutral lang tag otherwise; active item `bg-rail-active` + inset indigo rail, hover `bg-rail-hover`); non-empty query → results mode: meta line ("Ranked: title matches first, then full-text hits"), then one row per `DocHit` with title + snippet (snippet's matched terms rendered emphasized) + lang tag. Reading pane: `DocsMarkdown` for the current doc's content; `onNavigate` switches `currentPath` (unknown resolved path → no-op).

- [ ] **Step 1: Write the failing tests** in `DocsViewerModal.test.tsx`

Mock `../api/docs` (`vi.mock`) returning a small fixed bundle (docs-home + hooks EN/FR + one lang-null doc) — keep the fixture in the test file. Cover:
- `renders nothing when closed` — `isOpen: false` → no dialog.
- `opens on the documentation home doc` — dialog present, "Documentation home" active, pane shows the home fixture content.
- `opens a doc from the sidebar` — click "Hooks Guide" → crumb updates, pane re-renders.
- `switches the sidebar to results on query` — type "hook" in the search input → "TITLE MATCHES"/"FULL-TEXT MATCHES" sections appear; clear → groups return.
- `re-resolves variants when language flips` — rerender with `language: "fr"` → the FR title shows; fallback tags render where the variant is missing.
- `escape closes the modal` — `fireEvent.keyDown(dialog, { key: "Escape" })` → `onClose` called (Review Focus #5).
- `shows the loading then the loaded state` — a deferred mock promise → "Loading documentation…" then content.

- [ ] **Step 2: Run to verify they fail**

Run: `npm test -- src/components/DocsViewerModal.test.tsx`
Expected: FAIL (component missing).

- [ ] **Step 3: Implement `DocsViewerModal`** — shell copied from LogViewerModal's idioms (overlay `bg-black/65 backdrop-blur-sm`, dialog `glass-panel rounded-2xl border-frame-line`, `useModalA11y` with `initialFocusRef` on the search input, backdrop click closes, `animate-modal-in`/`animate-overlay-in`). Size: `h-[min(84dvh,760px)] w-[clamp(560px,85vw,1200px)]`. Layout per the approved mockup (`.zcode/mockups/docs-viewer-mockup.html` is the visual reference — rail classes above, sidebar `w-60`, pane `overflow-y-auto`).

- [ ] **Step 4: Run to verify they pass**

Run: `npm test -- src/components/DocsViewerModal.test.tsx`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/index.css src/profiles/web/src/components/DocsViewerModal.tsx src/profiles/web/src/components/DocsViewerModal.test.tsx
git commit -m "feat(web): DocsViewerModal — darker rail, grouped EN/FR sidebar, header search (#241)"
```

---

### Task 7: Entry points — command, shortcut, StatusBar, App wiring

**Files:**
- Modify: `src/profiles/web/src/hooks/useAppCommands.ts` — add `setShowDocsViewer: Dispatch<SetStateAction<boolean>>` to `AppCommandsDeps` (next to `setShowLogViewer`, line ~76); add to the `── View ──` section (after `view.commandPalette`, ~line 532):

```ts
{
  id: "view.documentation",
  title: "Open the documentation",
  group: "view",
  keywords: ["docs", "help", "guides", "manual"],
  keys: [{ key: "d", ctrl: true, shift: true }],
  enabled: true,
  run: () => deps.setShowDocsViewer(true),
},
```

- Modify: `src/profiles/web/src/components/StatusBar.tsx` — add `onOpenDocs?: () => void` prop; render a Tooltip-wrapped button (`BookOpen` lucide icon + `Docs` label, `aria-keyshortcuts="Control+Shift+D"`, tooltip "Documentation (Ctrl+Shift+D)") right after the Commands button block (line ~121), only when `onOpenDocs` is set.
- Modify: `src/profiles/web/src/App.tsx` — four sites:
  1. state next to `showLogViewer` (~line 132): `const [showDocsViewer, setShowDocsViewer] = useState<boolean>(false);`
  2. `anyModalOpen` (~line 1019): add `showDocsViewer ||`
  3. `useAppCommands` deps (~line 1090): `setShowDocsViewer,`
  4. `onEscape` (~line 1098): `setShowDocsViewer(false);`
  5. StatusBar props (~line 1213): `onOpenDocs={() => setShowDocsViewer(true)}`
  6. render `<DocsViewerModal isOpen={showDocsViewer} language={language} onClose={() => setShowDocsViewer(false)} />` beside the other modals (~line 1323).

**Interfaces:**
- Consumes: `DocsViewerModal` (Task 6); existing registry/StatusBar patterns.
- Produces: the three entry points of ruled decision 1.

**Test files (modify existing):**
- `src/profiles/web/src/hooks/useAppCommands.test.tsx` — append: `opens the documentation from the palette command` (command exists, id `view.documentation`, keys fire the setter — mirror the `view.logViewer` test at ~line 292); also assert `Ctrl+Shift+D` maps to `view.documentation` and not to `focus.directory` (registry-order check).
- `src/profiles/web/src/components/StatusBar.test.tsx` — append: `renders the docs button only when onOpenDocs is set` + tooltip text (mirror the palette-button test).
- `src/profiles/web/src/App.commandPalette.test.tsx` — append an App-level test (Review Focus #5): render `App` (same harness), `fireEvent.keyDown(window, { key: "d", ctrlKey: true, shiftKey: true })` → the docs dialog appears (`role="dialog"`); while open, `fireEvent.keyDown(window, { key: "r", ctrlKey: true })` does **not** trigger a config reload (globals inert); `fireEvent.keyDown(dialog, { key: "Escape" })` closes. Mock `../api/docs` like the other client mocks in that file's header (the modal's loader is module-mocked, so no virtual-module dependency at the App level).

- [ ] **Step 1: Write the failing tests** (the three appends above)
- [ ] **Step 2: Run to verify they fail**

Run: `npm test -- src/hooks/useAppCommands.test.tsx && npm test -- src/components/StatusBar.test.tsx && npm test -- src/App.commandPalette.test.tsx`
Expected: new tests FAIL.

- [ ] **Step 3: Implement** the three wiring changes (exact code above; App sites are one-liners).

- [ ] **Step 4: Run to verify they pass**

Run: `npm test` (full web suite — catches regressions in the palette/shortcut catalogs)
Expected: PASS, including all pre-existing suites.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/hooks/useAppCommands.ts src/profiles/web/src/components/StatusBar.tsx src/profiles/web/src/App.tsx src/profiles/web/src/hooks/useAppCommands.test.tsx src/profiles/web/src/components/StatusBar.test.tsx src/profiles/web/src/App.commandPalette.test.tsx
git commit -m "feat(web): docs viewer entry points — view.documentation command, Ctrl+Shift+D, StatusBar button (#241)"
```

---

### Task 8: Gates, dist, docs sync

**Files:**
- Modify: `src/profiles/web/dist/**` (rebuilt, committed per repo practice)
- Verify-only: `AGENTS.md` / `tests/AGENTS.md` sync — the new files live under `web/src/{utils,api,components}` which AGENTS.md summarizes at directory granularity; **no tree-section update required** unless the executor added a new top-level directory (it should not).

- [ ] **Step 1: Python gates (unchanged code — prove it)**

Run: `ruff format --check . && ruff check . && pylint src/profiles && pyright src/profiles && pytest -q`
Expected: all green (pre-existing baseline; macOS pyobjc pyright noise is known pre-existing).

- [ ] **Step 2: Web suite + build**

Run: `npm test && npm run build` (in `src/profiles/web`)
Expected: full suite green; build emits dist incl. the lazy docs chunk.

- [ ] **Step 3: Live check (repo-verified recipe)**

Run: `uv run profiles --server-only` (serves dist on :8088) — open the app, open the docs modal via the StatusBar button, the palette entry and Ctrl+Shift+D; flip EN/FR; search `if:`; click a relative link. Expect all to work; the stale-dist/SW-precache gotcha (hard-reload) applies if the app was open during rebuild.

- [ ] **Step 4: Commit dist**

```bash
git add src/profiles/web/dist
git commit -m "build(web): rebuild dist with the docs viewer (#241)"
```

- [ ] **Step 5: Report** — summarize tasks, gates and the live check to the user; PR opening stays with the user (standing practice).
