# In-App Documentation Viewer (Issue #241) — Design

- **Date**: 2026-11-28
- **Status**: **Approved — user agreed all 2026-11-28** (after the mockup review;
  surface-split ruling recorded as decision 6). Builder check passed 2026-11-28
  (3 findings, all resolved from repo facts; see "Builder check" at the end).
- **Issue**: [#241 — feat(web): in-app documentation viewer — StatusBar button, docs modal with sidebar, palette entry + shortcut](https://github.com/falbany/ProFiles/issues/241)
- **Rulings**: issue filed 2026-11-27 after the brainstorm playback (the issue body
  is the spec of record); Docusaurus rejected as the in-app engine 2026-11-27
  (MDX-hostile docs, no front matter, second Node toolchain, theme mismatch —
  plain markdown stays the single source of truth). Content delivery and the
  shortcut were the two decisions the issue left open; both were posed to the
  user 2026-11-28 with recommendations, and resolved as the recommendations
  (calls 1–2 below) when no answer came back. **Both are vetoable.**

## Intent

The guides under `docs/` (installation, configuration, hooks, columns, network,
advanced, operations — EN + FR) are unreachable from inside the app: a user
editing a `.profiles` file who needs the hooks `if:` grammar must leave the app
and navigate GitHub — impossible on the LAN-only/offline deployments that are a
first-class use case. The web UI already ships the full rendering stack
(`react-markdown` + `remark-gfm` powering `MarkdownMessage.tsx`); what is
missing is **discovery** and **a place to read**. A docs modal gives every
guide a home in-app, themed like the app, in the user's UI language, offline.

## Ruled decisions (ruled — not open for the builder)

1. **Three entry points**: a StatusBar button following the existing
   optional-callback pattern (`onOpenDocs?` — renders only when set, Tooltip +
   lucide icon like its neighbors); a command-palette entry ("Open the
   documentation"); a global keyboard shortcut surfaced through the command
   registry (the palette *is* the shortcuts sheet — `useAppCommands.ts` /
   `utils/commands.ts`, #224 architecture).
2. **Modal layout**: header bar (docs title, current document name, search
   input, close button) / sidebar (all bundled docs, grouped Guides / Advanced
   / Operations, EN/FR variant resolved by the current UI language) / main pane
   (selected markdown, app theme).
3. **Search lives in the header input**: empty query → normal grouped sidebar;
   non-empty → results list — title matches first (reusing the palette's
   fuzzy ranking, `fuzzyScore`/`rankCommands` in `utils/commands.ts`), then
   full-text hits across the bundled docs with a one-line snippet each. No new
   dependency and no backend.
4. **Language**: default to the variant matching the current UI language when
   a translation exists; the other variant one click away. Relative links
   between docs navigate inside the viewer; external links open in a browser.
5. **v1 out of scope**: highlighting matches inside the rendered markdown pane
   (react-markdown text-node annotation) — noted as a possible follow-up.
6. **Surface differentiation** (user ruling 2026-11-28, from the mockup
   review; **amended 2026-11-28** after live review): the sidebar is a
   **distinct, darker rail** against the reading pane and the header glass.
   **Dark:** deep-navy rail, elevated active pill, transparent reading pane.
   **Light (amended):** the two surfaces **swap** — the sidebar rides the
   panel glass (slate hover/active pills) and the **reading pane carries the
   slate tint** (`--app-docs-page`); the original slate-rail-over-white-glass
   read muddy against the dark overlay backdrop. Mockup:
   `.zcode/mockups/docs-viewer-mockup.html` (approved reference; its light
   artboard predates the amendment).
7. **No Docusaurus** and no other docs toolchain: the `docs/**/*.md` files are
   read as-is at build time. Plain markdown remains the single source of
   truth; the bundle is generated, never hand-copied.

## Goals

- Every user-facing guide readable in-app, themed, EN or FR, offline.
- Discovery: StatusBar button + palette entry + shortcut + the docs-home page
  as the landing document.
- Search that answers "where do hook `if:` conditions work?" in one query,
  reusing the palette's proven ranking.
- Zero new runtime dependencies, zero Python changes, zero packaging changes.

## Non-goals

- No server route, no wheel/packaging change for docs (issue scope: Python
  backend only if not bundled — we bundle).
- No in-pane match highlighting (v1 follow-up).
- No doc editing, exporting, versioning, or a public docs site.
- No persistence of viewer state (last-read doc, scroll position) — session
  state only, like the other modals.

## Anti-goals (would make this a failure)

- Bundled docs drifting from `docs/` (the bundle must be generated from the
  repo files at build time — never a hand-copied duplicate).
- A second markdown look: the pane must inherit the app's Tailwind tokens, not
  introduce a foreign theme.
- New runtime dependencies for search or rendering.
- Breaking the lean build: no second Node toolchain, no MDX retrofit of docs.

## Mechanics by layer

### Build-time bundle (Vite, no Python)

- A **Vite plugin in the web build** (pattern precedent: `vite.config.ts`
  already reads repo-root `pyproject.toml` at build time for
  `__APP_VERSION__`) scans `<repo>/docs/**/*.md`, **excluding**
  `docs/superpowers/**` (internal plans/specs) and `docs/design/**` (non-md
  assets), reads each file, and exposes the set to the client as a **virtual
  module** (e.g. `virtual:docs-bundle`) exporting a typed JSON blob. This
  works for both `npm run build` and the dev server, regardless of whether
  `build.py` ran — one mechanism, no copy step, no `fs.allow` games
  (`import.meta.glob` cannot reach outside the Vite root reliably).
- The plugin's mapping/exclusion logic lives in a **pure, unit-testable
  module** (e.g. `src/profiles/web/build/docsPlugin.ts`) that `vite.config.ts`
  imports thin — the config file stays a few lines, the logic gets tests.
- **Build-time metadata per doc** (docs have no front matter — verified during
  the Docusaurus recon): `title` parsed from the first level-1 heading;
  `lang` from the `.en.md` / `.fr.md` suffix (`null` = language-neutral);
  `pairId` + `group` from an **explicit allow-list mapping table** (one row
  per doc, self-documenting; a doc missing from the table is skipped with a
  build-time warning so internal docs can never leak into the bundle).
- **Degenerate-doc rules** (from the builder check): a **0-byte doc is
  skipped with a build warning** (bundling a blank pane helps no one; the
  allow-list row stays, so the doc appears automatically once content
  lands). A doc **with content but no level-1 heading** is bundled with a
  **filename-derived title** plus a build warning (fallback for the title
  rule). Both are build-time warnings, never errors — docs must not break
  the web build.
- **Lazy load**: the client imports the virtual module via dynamic `import()`
  on first modal open, so Vite splits it into its own chunk (~400 KB raw
  across 19 files, well under 100 KB gzipped) — startup bundle unaffected.
  Bonus: dist is SW-precached, so the PWA gains fully offline docs for free.

### Bundled set and grouping

| Group | Docs |
| --- | --- |
| Guides (landing) | `README.md` → **"Documentation home"**, the initial document on open |
| Guides | installation-guide (en/fr), configuration-profile (en/fr), configuration-matching-guide (**fr only, but 0-byte at HEAD — skipped by the empty-doc rule until content lands**; stub created in 68ab08b, never had content), hooks-guide (en/fr), columns-guide (en/fr), barcode-scanner (en/fr), network-server-guide (en/fr) |
| Advanced | advanced-guide.en.md + guide-avance.fr.md (different filenames, one `pairId`) |
| Operations | operations/log-format.md, performance-metrics-guide.md, column-library.md (**French content, neutral filename — mapped `lang: "fr"`**, see calls 11/13) |

### Front-end (`src/profiles/web/src`)

- **`DocsViewerModal.tsx`** (components/): shell follows the existing modal
  patterns (`useModalA11y`, Escape-to-close, glassmorphism tokens — LogViewer
  / ConfigEditor are the reference shells). Header: docs title + current doc
  name + search input + close. Sidebar: groups with EN/FR labels following the
  `language` prop; under each group the variant resolved for the current
  language; **darker rail per ruled decision 6** (distinct surface vs the
  pane/header glass, active pill inverted on the rail — exact token values in
  the approved mockup). Main pane: scrollable reading surface.
- **Language resolution** (pure helper, e.g. in `utils/docsBundle.ts`):
  for the current language pick the `pairId` member with the matching `lang`;
  a missing variant falls back to the other one **labeled in the sidebar**
  (e.g. "(FR)") rather than hidden — this covers `column-library.md`
  (French content under a neutral filename; see call 13); language-neutral
  docs (lang `null`) always
  show. Switching the UI language re-resolves live.
- **`DocsMarkdown.tsx`**: a dedicated renderer for the reading pane. Reuses
  the themed element mapping from `MarkdownMessage.tsx` (the same
  `markdownComponents` pattern) but **without `remark-breaks`** — docs are
  standard GFM with wrapped prose; chat-style hard breaks would mangle every
  wrapped line. The `unescapeMessageText` transform is NOT applied (that is
  for core message strings). Heading scale inside the pane: builder's call.
- **Links** (override of the `a` mapping in `DocsMarkdown`):
  - `http(s)://` → external, `target="_blank"` (as today).
  - Relative → resolve against the current doc's path; if the target is in
    the bundle, navigate in-viewer. Unresolvable relative targets (repo files
    outside the bundle) render as links to the corresponding GitHub blob URL
    (`https://github.com/falbany/ProFiles/blob/main/<resolved>`).
  - Same-doc anchors (`#section`) render inert in v1 (react-markdown adds no
    heading ids; adding `rehype-slug` is a dependency — declined). Possible
    follow-up with the highlighting work.
- **Search** (pure helper, unit-tested): title matches first via
  `fuzzyScore(doc.title, query)` (imported from `utils/commands.ts` — no
  re-implementation); then full-text: case-insensitive line scan across all
  bundled docs, one trimmed snippet per hit doc, ranked by hit count then
  title score. Results replace the sidebar while the query is non-empty; each
  row carries group + lang context; selecting one opens the doc (no
  scroll-to-match in v1). **Both language variants are searched** and tagged —
  this also surfaces FR-only content to EN users.
- **Entry-point wiring**:
  - `hooks/useAppCommands.ts`: new command `view.documentation`, group
    `"view"`, title "Open the documentation", keywords ["docs", "help",
    "guides", "manual"], keys `[{ key: "d", ctrl: true, shift: true }]`,
    run opens the modal — palette entry, global shortcut, and palette-listed
    binding all arrive through the existing registry.
  - `components/StatusBar.tsx`: `onOpenDocs?: () => void` prop, Tooltip-wrapped
    `BookOpen` button placed with the other buttons (exact position: builder's).
  - `App.tsx`: `showDocsViewer` state, `onOpenDocs` callback, modal render
    with `language={language}`.

### Tests (vitest, colocated `*.test.tsx`)

- `docsPlugin` (pure module): exclusion of superpowers/design, allow-list
  skip-with-warning, lang parsing from suffix, title extraction from the
  first `#` heading, pairId/group mapping completeness against the real
  `docs/` tree, **0-byte skip + no-H1 filename-derived title** (degenerate
  rules, fixtures for both).
- Bundle helpers: variant resolution (exact match, missing-EN → labeled-FR
  fallback, language-neutral), grouping order.
- Search: title-first ranking, full-text snippet extraction, empty query →
  grouped list mode.
- `DocsMarkdown`: GFM tables/headings render; **wrapped prose does NOT get
  hard-broken** (pins the `remark-breaks` omission); external links open in a
  new tab; relative links invoke the navigation handler; anchors inert.
- `DocsViewerModal`: sidebar groups render, doc opens on click, search
  switches to results, close paths (X / Escape), language switch re-resolves.
- App-level: palette command + Ctrl+Shift+D open the modal; StatusBar button
  renders only when `onOpenDocs` is set (existing pattern tests as models).
- Rebuild `web/dist` and commit it, per current repo practice.

## Constraints

- Layer boundaries per AGENTS.md: viewer logic is presentational; search /
  variant / ranking helpers are pure functions in `utils/` (stateless,
  framework-agnostic).
- Quality gates: ruff (no Python touched — still runs), pylint, pyright,
  pytest coverage, **web suite green**, dist rebuilt + committed.
- Issue #241 is the spec of record; this document refines it (virtual-module
  mechanics, allow-list, pairing, link fallback) and corrects one of its
  assumptions: the "grouped Guides/Advanced/Operations" list needs a pairing
  table, not filename stems — the advanced guide's FR variant has a different
  filename (`guide-avance.fr.md`).

## Calls I made (user may veto while reading)

1. **Content delivery = build-time bundling** via a Vite virtual module; no
   server route, no packaging change (was the issue's preferred option and
   yesterday's recorded lean; offline-first + zero Python decided it).
2. **Shortcut = Ctrl+Shift+D** — slots into the modal family (Ctrl+Shift+L
   log viewer / T theme / B camera / P palette), D for docs. The browser
   conflict (bookmark-all-tabs) is tolerated per the shell-first precedent
   (Ctrl+Shift+P = incognito, Ctrl+T = new tab, Ctrl+K). No F1 alias.
3. **`docs/README.md` is bundled as "Documentation home"** and is the
   initial document on open (it is a real docs index — gives first-time users
   the pointer the issue asks for).
4. **Explicit allow-list mapping** (doc → group + pairId) instead of filename
   parsing; unknown docs are skipped with a build warning.
5. **Search covers both language variants**, results tagged EN/FR.
6. **Unresolvable relative links → GitHub blob URL** (GitHub stays reachable
   as the source of truth for non-bundled files).
7. **Anchor links inert in v1** (no rehype-slug dependency).
8. **Docs pane drops `remark-breaks`** while reusing every other themed
   mapping of `MarkdownMessage`.
9. **Language-mismatched docs shown labeled "(FR)"** under EN UI rather than
   hidden (mechanism unchanged; the live example is now `column-library.md` —
   see call 13 — since the matching guide is an empty stub, call 11).
10. **Lazy chunk** for the bundle (dynamic import on first open).
11. **0-byte docs skipped with a build warning** (the matching guide is an
    empty stub at HEAD, created in 68ab08b, never had content — a blank pane
    helps no one; its allow-list row stays, so it appears automatically once
    content lands). Docs with content but no level-1 heading are bundled with
    a filename-derived title + warning.
12. **Landing doc accepted as-is** — `docs/README.md`'s "For Developers"
    tail (ruff/pytest/AGENTS.md sections, project-structure tree) ships
    in-app, and its `../README.md` Support link resolves to a GitHub blob
    URL under call 6, dead on offline/LAN deployments. Content is read
    as-is per the anti-goal; cleaning the developer tail upstream is a docs
    task, not a viewer task, and the bundle improves automatically when it
    happens. **This is the finding the builder check flagged for a user
    ruling — veto to pick a different landing doc (or a generated index,
    a mechanism change).**
13. **`column-library.md` is mapped `lang: "fr"`** in the allow-list (its
    content is French under a neutral filename; the build cannot fix the
    content, only label it honestly). Under FR UI it resolves first-class;
    under EN UI it shows labeled "(FR)".

## Left to the builder

- Exact modal shell, typography scale of the reading pane, sidebar
  width/scroll behavior (match existing modals).
- Placement of the plugin module and its tests; shape of the virtual module
  export (JSON string vs structured object).
- Snippet truncation length and result-row layout.
- Exact StatusBar button position among its neighbors.
- Heading-slug behavior if the builder finds anchors are actually common in
  the docs (grep first; only escalate to a dependency via a note in the PR).

## Builder check (2026-11-28)

A fresh reviewer spot-checked every named function, pattern, and repo claim in
this document against the repo and issue #241. All mechanical claims verified:
`fuzzyScore`/`rankCommands` semantics, `MarkdownMessage.tsx` mapping + plugins,
`StatusBar` optional-callback pattern, `useAppCommands` registry shape,
`vite.config.ts`'s pyproject fs-read precedent, Vite 6 `resolveId`/`load`
virtual module feasibility in dev + build, PWA precache coverage of the lazy
chunk, dist-committed practice, and the docs tree (19 files, no front matter,
no raw HTML, no real images — the only `![...]` are inside code spans, ~343 KB).

Three findings, all resolved from repo facts without new user input except
call 12 (flagged for veto):

1. **`docs/configuration-matching-guide.fr.md` is 0 bytes at HEAD** — the
   design's FR-only flagship example is an empty stub (created in 68ab08b,
   never had content). Resolved: empty-doc skip rule (call 11); the
   labeled-(FR) fallback path stays live via `column-library.md` (call 13).
   The title rule gained a no-H1 fallback in the same ruling.
2. **`docs/column-library.md` is French content under a language-neutral
   filename** (H1 "Bibliothèque de Colonnes Dynamiques…", while
   `docs/README.md`'s index labels it English). Resolved: mapped
   `lang: "fr"` in the allow-list (call 13).
3. **The landing doc carries a developer-facing tail and a
   dead-on-offline Support link** (`../README.md` → GitHub blob under call
   6). Resolved as call 12 (accept as-is, vetoable) — the alternative
   answers (different landing doc, build-time generated index) would change
   the bundle mechanism and are not recommended.

Also folded in: `ShortcutSpec` now carries an `alias?` flag (newer than the
design's recon) — builder detail; the Ctrl+Shift+D tri-state overlap with
`focus.directory` is resolved by registry list order (View precedes Focus);
`npm run build` runs `tsc -b`, so the virtual module needs an ambient type
declaration (builder detail).
