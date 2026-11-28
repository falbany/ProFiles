// @vitest-environment jsdom
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";

import { DocsMarkdown } from "./DocsMarkdown";

/** The bundled set used across these tests (paths relative to docs/). */
const BUNDLED = new Set(["other.md", "operations/log-format.md", "hooks-guide.en.md"]);

function renderDoc(text: string, currentPath = "hooks-guide.en.md") {
  const onNavigate = vi.fn();
  render(<DocsMarkdown text={text} currentPath={currentPath} isBundled={(p) => BUNDLED.has(p)} onNavigate={onNavigate} />);
  return onNavigate;
}

describe("DocsMarkdown", () => {
  it("renders GFM tables and headings", () => {
    renderDoc("# Title\n\n| a | b |\n| - | - |\n| 1 | 2 |");
    expect(screen.getByRole("table")).toBeTruthy();
    expect(screen.getByText("Title").tagName).toMatch(/^H\d$/);
  });

  it("does not hard-break wrapped prose", () => {
    // No remark-breaks here: a single newline inside a paragraph stays a
    // soft break (rendered space), NOT a <br> (Review Focus #3).
    render(<DocsMarkdown text={"first line\nsecond line"} currentPath="x.md" isBundled={() => false} onNavigate={vi.fn()} />);
    const paragraphs = document.querySelectorAll("p");
    expect(paragraphs).toHaveLength(1);
    expect(paragraphs[0].querySelector("br")).toBeNull();
    expect(paragraphs[0].textContent).toContain("first line");
    expect(paragraphs[0].textContent).toContain("second line");
  });

  it("opens external links in a new tab", () => {
    renderDoc("[site](https://example.com)");
    const link = screen.getByText("site").closest("a")!;
    expect(link.getAttribute("href")).toBe("https://example.com");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toContain("noopener");
  });

  it("navigates in-viewer for bundled relative links", () => {
    const onNavigate = renderDoc("[other](./other.md)");
    fireEvent.click(screen.getByText("other"));
    expect(onNavigate).toHaveBeenCalledWith("other.md", null);
  });

  it("passes the anchor for section links", () => {
    const onNavigate = renderDoc("[other](./other.md#setup)");
    fireEvent.click(screen.getByText("other"));
    expect(onNavigate).toHaveBeenCalledWith("other.md", "setup");
  });

  it("renders anchors inert", () => {
    const onNavigate = renderDoc("[jump](#intro)");
    const el = screen.getByText("jump");
    expect(el.closest("a")).toBeNull();
    fireEvent.click(el);
    expect(onNavigate).not.toHaveBeenCalled();
  });

  it("falls back to a GitHub blob URL for unbundled relative targets", () => {
    renderDoc("[config](../pyproject.toml)");
    const link = screen.getByText("config").closest("a")!;
    expect(link.getAttribute("href")).toBe("https://github.com/falbany/ProFiles/blob/main/pyproject.toml");
    expect(link.getAttribute("target")).toBe("_blank");
  });
});
