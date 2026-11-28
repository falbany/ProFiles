import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

import { resolveDocPath } from "../utils/docsBundle";
import { markdownComponents } from "./MarkdownMessage";

const GITHUB_BLOB_BASE = "https://github.com/falbany/ProFiles/blob/main/";

const LINK_CLASSES = "text-chip-indigo-text underline underline-offset-2 hover:text-ink";

export interface DocsMarkdownProps {
  /** Raw markdown of the current document. */
  text: string;
  /** The current document's path (relative to docs/) — the base for relative links. */
  currentPath: string;
  /** Membership test for the bundled set — unbundled targets fall back to GitHub. */
  isBundled: (docPath: string) => boolean;
  /** In-viewer navigation: (resolved path, anchor or null). */
  onNavigate: (path: string, anchor: string | null) => void;
}

/**
 * The reading-pane renderer (issue #241). Same themed element mapping as
 * MarkdownMessage — but WITHOUT remark-breaks (docs are standard GFM with
 * wrapped prose; chat-style hard breaks would mangle every wrapped line) and
 * WITHOUT the core-message unescape pass (that transform is for message
 * strings, not documents).
 *
 * Link classification (spec ruling 4 + call 6): absolute http(s) opens in a
 * browser; a relative target inside the bundle navigates in-viewer; one
 * outside it falls back to the GitHub blob URL; a same-doc `#anchor` is
 * inert in v1 (no heading ids without a rehype-slug dependency).
 */
export function DocsMarkdown({ text, currentPath, isBundled, onNavigate }: DocsMarkdownProps) {
  const components: Components = {
    ...markdownComponents,
    a: ({ children, href }) => {
      if (!href) {
        return <span className={LINK_CLASSES}>{children}</span>;
      }
      if (/^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith("//")) {
        return (
          <a href={href} target="_blank" rel="noopener noreferrer" className={LINK_CLASSES}>
            {children}
          </a>
        );
      }
      const anchorIndex = href.indexOf("#");
      const anchor = anchorIndex === -1 ? null : (href.slice(anchorIndex + 1) || null);
      if (href.startsWith("#")) {
        // Same-document section link: inert until heading anchors exist (v1).
        return <span className={LINK_CLASSES}>{children}</span>;
      }
      const target = resolveDocPath(currentPath, href);
      if (!isBundled(target)) {
        // A target escaping the docs tree (`../pyproject.toml`) lives at the
        // repo root on GitHub — strip the climb-out for a clean blob URL.
        const repoPath = target.replace(/^(?:\.\.\/)+/, "");
        return (
          <a href={`${GITHUB_BLOB_BASE}${repoPath}`} target="_blank" rel="noopener noreferrer" className={LINK_CLASSES}>
            {children}
          </a>
        );
      }
      return (
        <button type="button" onClick={() => onNavigate(target, anchor)} className={LINK_CLASSES}>
          {children}
        </button>
      );
    },
  };
  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
      {text}
    </ReactMarkdown>
  );
}
