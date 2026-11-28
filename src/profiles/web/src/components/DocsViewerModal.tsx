import { useEffect, useMemo, useRef, useState } from "react";
import { BookOpen, ChevronRight, RotateCw, Search, X } from "lucide-react";

import { loadDocs } from "../api/docs";
import {
  DOC_GROUP_ORDER,
  groupLabel,
  resolveDocs,
  searchDocs,
  type BundledDoc,
  type DocHit,
  type ResolvedDoc,
} from "../utils/docsBundle";
import { useModalA11y } from "../hooks/useModalA11y";
import { DocsMarkdown } from "./DocsMarkdown";

export interface DocsViewerModalProps {
  isOpen: boolean;
  /** Current UI language — resolves the EN/FR document variant (ruled decision 4). */
  language: "en" | "fr";
  onClose: () => void;
}

/** Sidebar label: manifest label override, else the parsed title. */
function docName(doc: BundledDoc): string {
  return doc.label ?? doc.title;
}

/** Tag for a sidebar/result row: amber "(FR)" fallback, else the variant, else none. */
function LangTag({ doc, isFallback }: { doc: BundledDoc; isFallback?: boolean }) {
  if (isFallback) {
    return (
      <span
        className={`flex-none rounded-full border border-chip-amber-border bg-chip-amber-bg px-1.5 py-px text-[9px] tracking-wide text-chip-amber-text`}
      >
        ({doc.lang?.toUpperCase()})
      </span>
    );
  }
  if (!doc.lang) return null;
  return (
    <span className="flex-none rounded-full border border-line bg-elevated px-1.5 py-px text-[9px] tracking-wide text-ink-faint">
      {doc.lang.toUpperCase()}
    </span>
  );
}

/** Emphasize the query terms inside a result snippet (literal, case-insensitive). */
function Highlighted({ snippet, query }: { snippet: string; query: string }) {
  const terms = query
    .trim()
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!terms.length) return <>{snippet}</>;
  const parts = snippet.split(new RegExp(`(${terms.join("|")})`, "gi"));
  return (
    <>
      {parts.map((part, index) =>
        terms.includes(part.toLowerCase().replace(/[.*+?^${}()|[\]\\]/g, "\\$&")) ? (
          // Split by a capturing group of escaped literals: matched parts only.
          <em key={index} className="font-medium not-italic text-chip-indigo-text">
            {part}
          </em>
        ) : (
          part
        ),
      )}
    </>
  );
}

/**
 * The in-app documentation viewer (issue #241): header search, grouped EN/FR
 * sidebar on a distinct darker rail (ruled decision 6), markdown reading
 * pane. The bundle arrives lazily from `virtual:docs-bundle` via loadDocs —
 * first open pays the chunk fetch, the startup bundle never does.
 */
export function DocsViewerModal({ isOpen, language, onClose }: DocsViewerModalProps) {
  const [docs, setDocs] = useState<BundledDoc[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [currentPath, setCurrentPath] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const searchInputRef = useRef<HTMLInputElement | null>(null);
  const handleDialogKeyDown = useModalA11y({
    isOpen,
    onClose,
    dialogRef,
    initialFocusRef: searchInputRef,
  });

  // Load the bundle when the modal opens; a failed load offers Retry (the
  // loader memoizes success, so retry only re-attempts after a failure).
  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    loadDocs()
      .then((loaded) => {
        if (!cancelled) {
          setDocs(loaded);
          setFailed(false);
        }
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [isOpen]);

  const resolved: ResolvedDoc[] = useMemo(
    () => (docs ? resolveDocs(docs, language) : []),
    [docs, language],
  );
  const hits: DocHit[] = useMemo(
    () => (docs && query.trim() ? searchDocs(docs, query) : []),
    [docs, query],
  );
  const bundledPaths = useMemo(() => new Set((docs ?? []).map((doc) => doc.path)), [docs]);

  // Derived selection: explicit pick, else the landing doc (ruled call 3).
  const currentDoc = useMemo(() => {
    if (!docs) return null;
    return (
      docs.find((doc) => doc.path === currentPath) ??
      docs.find((doc) => doc.pairId === "docs-home") ??
      docs[0] ??
      null
    );
  }, [docs, currentPath]);

  // A switched document starts at the top: the scroll container persists
  // across renders, so its offset must be reset explicitly.
  const paneRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (paneRef.current) paneRef.current.scrollTop = 0;
  }, [currentDoc?.path]);

  if (!isOpen) return null;

  const searching = query.trim().length > 0;

  return (
    <div
      className="animate-overlay-in fixed inset-0 z-[var(--z-modal)] flex items-center justify-center bg-black/65 p-3 backdrop-blur-sm sm:p-6"
      onClick={onClose}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="docs-viewer-title"
        onKeyDown={handleDialogKeyDown}
        onClick={(event) => event.stopPropagation()}
        className="animate-modal-in flex h-[min(84dvh,760px)] w-[clamp(560px,85vw,1200px)] min-h-0 flex-col overflow-hidden rounded-xl border border-frame-line glass-panel sm:rounded-2xl"
      >
        {/* ── Header bar: title + crumb + search + shortcut + close ── */}
        <div className="flex flex-wrap items-center gap-3 border-b border-line px-5 py-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-chip-indigo-bg">
              <BookOpen className="h-5 w-5 text-chip-indigo-text" aria-hidden="true" />
            </span>
            <div className="flex min-w-0 items-center gap-1.5 text-sm">
              <h2 id="docs-viewer-title" className="font-semibold text-ink">
                Documentation
              </h2>
              {currentDoc && (
                <span className="flex min-w-0 items-center gap-1.5 text-xs text-ink-faint">
                  <ChevronRight className="h-3 w-3 flex-none" aria-hidden="true" />
                  <span className="truncate font-medium text-ink-secondary">{docName(currentDoc)}</span>
                </span>
              )}
            </div>
          </div>

          {/* Fills the space between the crumb and the close button. */}
          <div className="relative min-w-[200px] flex-1">
            <Search
              className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-faint"
              aria-hidden="true"
            />
            <input
              ref={searchInputRef}
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              aria-label="Search documentation"
              placeholder="Search documentation…"
              className="focus-ring h-8 w-full rounded-md border border-line bg-elevated pl-8 pr-14 text-xs text-ink placeholder:text-ink-faint"
            />
            {searching && (
              <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[10px] text-ink-faint">
                {hits.length} hit{hits.length === 1 ? "" : "s"}
              </span>
            )}
          </div>

          <kbd className="hidden rounded border border-line bg-elevated px-1.5 py-0.5 font-mono text-[10px] text-ink-muted sm:block">
            Ctrl+Shift+D
          </kbd>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close documentation"
            className="focus-ring rounded-md p-1.5 text-ink-muted hover:text-ink"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        {/* ── Body: rail + reading pane ── */}
        <div className="flex min-h-0 flex-1">
          <nav
            aria-label="Documentation contents"
            className="w-60 flex-none overflow-y-auto border-r border-line bg-rail px-2.5 py-3"
          >
            {failed && (
              <div className="px-2 py-2 text-xs text-ink-secondary">
                <p>Could not load the documentation.</p>
                <button
                  type="button"
                  onClick={() => {
                    setFailed(false);
                    setDocs(null);
                    loadDocs()
                      .then(setDocs)
                      .catch(() => setFailed(true));
                  }}
                  className="focus-ring mt-2 inline-flex items-center gap-1.5 rounded-md border border-line bg-elevated px-2 py-1 text-xs text-ink-secondary hover:text-ink"
                >
                  <RotateCw className="h-3 w-3" aria-hidden="true" />
                  Retry
                </button>
              </div>
            )}

            {!failed && !docs && (
              <p className="px-2 py-2 text-xs text-ink-faint">Loading documentation…</p>
            )}

            {docs && !searching && (
              <>
                {DOC_GROUP_ORDER.map((group) => {
                  const entries = resolved.filter((entry) => entry.doc.group === group);
                  if (!entries.length) return null;
                  return (
                    <div key={group} className="mb-3">
                      <p className="px-2 pb-1 pt-2 text-[10px] font-bold uppercase tracking-widest text-ink-faint">
                        {groupLabel(group, language)}
                      </p>
                      {entries.map(({ doc, isFallback }) => {
                        const active = currentDoc?.path === doc.path;
                        return (
                          <button
                            key={doc.path}
                            type="button"
                            onClick={() => setCurrentPath(doc.path)}
                            aria-current={active ? "true" : undefined}
                            className={`focus-ring flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left text-[13px] ${
                              active
                                ? "bg-rail-active font-semibold text-ink shadow-[inset_2px_0_0_#6366f1]"
                                : "text-ink-secondary hover:bg-rail-hover hover:text-ink"
                            }`}
                          >
                            <span className="min-w-0 flex-1 truncate">{docName(doc)}</span>
                            <LangTag doc={doc} isFallback={isFallback} />
                          </button>
                        );
                      })}
                    </div>
                  );
                })}
              </>
            )}

            {docs && searching && (
              <>
                <p className="px-2 pb-2 text-[11px] leading-snug text-ink-faint">
                  Ranked: title matches first, then full-text hits. Both languages searched.
                </p>
                {(["title", "fulltext"] as const).map((kind) => {
                  const kindHits = hits.filter((hit) => hit.kind === kind);
                  if (!kindHits.length) return null;
                  return (
                    <div key={kind} className="mb-3">
                      <p className="px-2 pb-1 pt-2 text-[10px] font-bold uppercase tracking-widest text-ink-faint">
                        {kind === "title" ? "Title matches" : "Full-text matches"}
                      </p>
                      {kindHits.map((hit) => (
                        <button
                          key={`${hit.kind}:${hit.doc.path}`}
                          type="button"
                          onClick={() => setCurrentPath(hit.doc.path)}
                          className="focus-ring block w-full rounded-md px-2.5 py-1.5 text-left hover:bg-rail-hover"
                        >
                          <span className="flex items-center gap-2">
                            <span className="min-w-0 flex-1 truncate text-[13px] text-ink-secondary">
                              {docName(hit.doc)}
                            </span>
                            <LangTag doc={hit.doc} />
                          </span>
                          {hit.snippet && (
                            <span className="mt-0.5 block truncate text-[11px] text-ink-faint">
                              <Highlighted snippet={hit.snippet} query={query} />
                            </span>
                          )}
                        </button>
                      ))}
                    </div>
                  );
                })}
                {!hits.length && (
                  <p className="px-2 py-2 text-xs text-ink-faint">No matches for “{query.trim()}”.</p>
                )}
              </>
            )}
          </nav>

          {/* Reading pane — carries the surface tint in light (amended
              decision 6: light swaps rail/pane backgrounds) */}
          <div
            ref={paneRef}
            data-testid="docs-pane"
            className="min-w-0 flex-1 overflow-y-auto bg-docs-page px-6 py-6 sm:px-9"
          >
            {currentDoc && (
              <article key={currentDoc.path} className="max-w-[72ch]">
                <DocsMarkdown
                  text={currentDoc.content}
                  currentPath={currentDoc.path}
                  isBundled={(docPath) => bundledPaths.has(docPath)}
                  onNavigate={(docPath) => {
                    if (bundledPaths.has(docPath)) setCurrentPath(docPath);
                  }}
                />
              </article>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
